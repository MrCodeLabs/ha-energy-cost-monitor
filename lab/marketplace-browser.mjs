import assert from "node:assert/strict";
import {execFile, spawn} from "node:child_process";
import {mkdir, readFile} from "node:fs/promises";
import {join} from "node:path";
import {setTimeout as delay} from "node:timers/promises";
import {promisify} from "node:util";

const config = process.argv[2];
const profile = join(config, "browser-profile");
const downloads = join(config, "browser-downloads");
const origin = "http://127.0.0.1:8123";
const {token, report} = JSON.parse(await readFile(join(config, "browser-ticket.json"), "utf8"));
await mkdir(downloads);

async function eventually(check) {
  for (let attempt = 0; attempt < 150; attempt++) {
    const result = await check();
    if (result) return result;
    await delay(100);
  }
  throw new Error("The browser or download did not become ready.");
}

// This function runs inside Chromium, on the loopback origin of the lab's HA.
async function exercise(accessToken, reportId) {
  function check(condition, message) {
    if (!condition) throw new Error(message);
  }
  async function waitFor(value) {
    for (let i = 0; i < 160; i++) {
      const item = value();
      if (item) return item;
      await new Promise(resolve => setTimeout(resolve, 75));
    }
    throw new Error("The expected card control or data was unavailable.");
  }
  const viewport = document.createElement("meta");
  viewport.name = "viewport";
  viewport.content = "width=device-width, initial-scale=1";
  document.head.append(viewport);
  document.body.style.margin = "8px";
  const script = document.createElement("script");
  script.src = "/energy_cost_monitor/energy-cost-monitor-card.js";
  await new Promise((resolve, reject) => {
    script.onload = resolve;
    script.onerror = reject;
    document.head.append(script);
  });
  const zone = "Europe/Ljubljana";
  function request(url, method = "GET", data) {
    return fetch(url, {
      method,
      headers: {Authorization: "Bearer " + accessToken, "Content-Type": "application/json"},
      body: data === undefined ? undefined : JSON.stringify(data),
    });
  }
  const card = document.createElement("energy-cost-monitor-card");
  card.setConfig({});
  card.hass = {
    language: "sl",
    config: {time_zone: zone},
    fetchWithAuth: request,
    async callApi(method, path, data) {
      const response = await request("/api/" + path, method, data);
      if (!response.ok) throw new Error("HA API returned " + response.status);
      return response.json();
    },
  };
  document.body.replaceChildren(card);
  const control = id => card.shadowRoot.getElementById(id);
  await waitFor(() => card._data);
  control("ecm-days-previous-month").click();
  await waitFor(() => card._dataPeriod === "previous-month");
  const {start, end} = card._data;
  const formatter = new Intl.DateTimeFormat("en-CA", {timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23"});
  const localBoundary = value => Object.fromEntries(
    formatter.formatToParts(new Date(value * 1000)).map(({type, value}) => [type, value])
  );
  const first = localBoundary(start);
  const last = localBoundary(end);
  const now = localBoundary(Date.now() / 1000);
  check(first.day === "01" && first.hour === "00" && first.minute === "00", "Incorrect previous month start");
  check(last.day === "01" && last.hour === "00" && last.minute === "00"
    && last.month === now.month && last.year === now.year, "Incorrect previous month end");
  const content = card.shadowRoot.querySelector(".content");
  check(window.innerWidth === 390 && content.scrollWidth <= content.clientWidth + 1, "Mobile layout overflow");

  control("ecm-tab-reports").click();
  const frozen = await waitFor(() => control("ecm-report-" + reportId));
  frozen.open = true;
  const csv = [...frozen.querySelectorAll("button")].find(button => button.textContent === "CSV");
  check(Boolean(csv), "Missing CSV export action");
  csv.click();

  control("ecm-section-invoices").click();
  const amount = await waitFor(() => control("ecm-invoice-import_kwh"));
  const offer = control("ecm-invoice-offer");
  offer.value = "offer-a";
  offer.dispatchEvent(new Event("change"));
  amount.value = "42,125";
  amount.dispatchEvent(new Event("input"));
  control("ecm-invoice-preview").click();
  const save = await waitFor(() => control("ecm-invoice-save"));
  const preview = card.shadowRoot.querySelector(".invoice-table");
  check(preview.textContent.includes("42,125 kWh"), "Missing localized invoice quantity");
  check(preview.querySelector("tbody tr").querySelectorAll("td")[2].textContent === "—", "Incomplete energy has a difference");
  const invoiceContent = card.shadowRoot.querySelector(".content");
  check(invoiceContent.scrollWidth <= invoiceContent.clientWidth + 1, "Invoice comparison overflows the panel");
  save.click();
  const saved = await waitFor(() => card.shadowRoot.querySelector('button[id^="ecm-invoice-open-"][aria-expanded="true"]'));
  const id = saved.id.slice("ecm-invoice-open-".length);
  const read = await request("/api/energy_cost_monitor/report?id=" + id);
  check(read.ok, "Saved invoice is unavailable");
  const persisted = await read.json();
  check(persisted.kind === "invoice_comparison" && persisted.rows[0].invoice === "42.125", "Invoice values were not persisted");
  saved.click();
  control(saved.id).click();
  const reopened = await waitFor(() => control(saved.id)?.getAttribute("aria-expanded") === "true" && control(saved.id));
  const invoiceCsv = [...reopened.parentElement.querySelectorAll("button")].find(button => button.textContent === "CSV");
  invoiceCsv.click();
  return "Previous month, baseline report and invoice comparison exercised at 390 px.";
}

const browser = spawn(process.env.ECM_LAB_CHROME || "google-chrome", ["--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
  "--disable-background-networking", "--no-first-run", "--remote-debugging-port=0",
  `--user-data-dir=${profile}`, "about:blank"], {stdio: "ignore", windowsHide: true});
let socket;
try {
  const [port, endpoint] = await eventually(async () => {
    if (browser.exitCode !== null) throw new Error("Chromium exited before becoming ready.");
    const value = await readFile(join(profile, "DevToolsActivePort"), "utf8").catch(() => "");
    const fields = value.trim().split("\n");
    return fields.length === 2 ? fields : null;
  });
  socket = new WebSocket(`ws://127.0.0.1:${port}${endpoint}`);
  const pending = new Map();
  let sequence = 0;
  socket.addEventListener("message", ({data}) => {
    const {id, result, error} = JSON.parse(data);
    if (!pending.has(id)) return;
    const {resolve, reject} = pending.get(id);
    pending.delete(id);
    if (error) reject(new Error(error.message));
    else resolve(result);
  });
  await new Promise((resolve, reject) => {
    socket.addEventListener("open", resolve, {once: true});
    socket.addEventListener("error", reject, {once: true});
  });
  function send(method, params = {}, sessionId) {
    const id = ++sequence;
    return new Promise((resolve, reject) => {
      pending.set(id, {resolve, reject});
      socket.send(JSON.stringify({id, method, params, sessionId}));
    });
  }
  const {targetInfos} = await send("Target.getTargets");
  const page = targetInfos.find(item => item.type === "page");
  const {sessionId} = await send("Target.attachToTarget", {targetId: page.targetId, flatten: true});
  await send("Browser.setDownloadBehavior", {behavior: "allow", downloadPath: downloads});
  await send("Emulation.setDeviceMetricsOverride", {width: 390, height: 844, deviceScaleFactor: 1, mobile: true}, sessionId);
  await send("Page.navigate", {url: origin + "/energy_cost_monitor/energy-cost-monitor-card.js"}, sessionId);
  await eventually(async () => {
    const {result} = await send("Runtime.evaluate", {expression: "location.origin + ' ' + document.readyState"}, sessionId);
    return result.value === origin + " complete";
  });
  const result = await send("Runtime.evaluate", {
    expression: `(${exercise})(${JSON.stringify(token)},${JSON.stringify(report)})`,
    awaitPromise: true,
    returnByValue: true,
  }, sessionId);
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description ?? "Browser exercise failed");
  const csv = await eventually(() => readFile(join(downloads, "energy-report.csv"), "utf8").catch(() => null));
  assert.match(csv, /^record,start_utc,role_or_scenario,energy_kwh,/);
  assert.match(csv, /\nenergy,/);
  const invoice = await eventually(() => readFile(join(downloads, "electricity-invoice-comparison.csv"), "utf8").catch(() => null));
  assert.match(invoice, /^Month,Profile version,Item,Unit,Estimate,Invoice,Invoice minus estimate/);
  assert.match(invoice, /,Imported energy,kWh,[^,]*,42\.125,,/);
  console.log(result.result.value, "Both CSV downloads contain the expected data.");
  await send("Browser.close");
} finally {
  socket?.close();
  if (browser.pid) {
    // Close the process tree that owns this disposable profile.
    await promisify(execFile)("pkill", ["-TERM", "-P", String(browser.pid)]).catch(() => {});
    browser.kill();
  }
}
