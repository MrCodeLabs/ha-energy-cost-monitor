# Replacing a meter while retaining history

The configured Home Assistant entity ID and measurement unit identify the source
in the existing ledger. This procedure applies when the new meter can publish
the same cumulative measurement under that stable entity ID and unit.

1. Make a consistent Home Assistant backup with both Energy Cost Monitor stores.
   Record the last trusted timestamp and export any reports you need.
2. Disable the Energy Cost Monitor config entry before changing the underlying
   meter. Keep the entry and both databases.
3. Configure the new meter or an existing stable proxy entity to expose the same
   entity ID, measurement and unit. Confirm the new state and its unit in
   Home Assistant before enabling the entry.
4. Re-enable the entry. Startup breaks continuity and uses the first fresh
   reading as a new baseline. Check that the closed historical period and
   saved reports remain accessible, and that the next readings produce plausible
   deltas. Intervals spanning the cutover can have incomplete coverage.

If the source identity or unit must change, keep the backup and the existing
history. The reconfigure flow protects against opening the old ledger with an
incompatible source identity. A migration between different identities remains
an open item.

## Kratek postopek

Pred menjavo naredi kopijo obeh zbirk in v Home Assistantu začasno onemogoči
vnos Energy Cost Monitor. Nastavi novi števec na isti ID entitete, isto vrsto
kumulativne meritve in isto enoto. Ko nov števec oddaja sveže podatke, omogoči
vnos in preveri staro zgodovino, shranjena poročila ter nove prirastke.
Prvi sveži odčitek po vklopu določi novo izhodišče. Pri drugem ID-ju ali enoti
počakaj na podprt postopek selitve in ohrani kopijo.
