/* Volvo Plus dashboard panel for Home Assistant. Single file, no dependencies. */

const DOMAIN = "volvo_plus";

const T = {
  sv: {
    title: "Volvo", refresh: "Uppdatera", locked: "Låst", unlocked: "Olåst", charging: "Laddar",
    engineOn: "Motor igång", controls: "Kontroller", schedule: "Automation", status: "Bilens status",
    battery: "Batteri & laddning", range: "Räckvidd & bränsle", driving: "Körning & statistik",
    service: "Service", tyres: "Däck", warnings: "Varningar & vätskor", location: "Plats",
    connection: "Anslutning", allData: "All data", search: "Sök…", noEntities: "Hittar inga Volvo Plus-entiteter. Lägg till integrationen först.",
    lock: "Lås", unlock: "Lås upp", flash: "Blinka", honk: "Tuta", honkFlash: "Tuta + blinka",
    heatOn: "Starta värmare", heatOff: "Stoppa värmare", engOn: "Starta bilen", engOff: "Stoppa motor",
    reduced: "Lås (reducerat)", refreshAll: "Läs av bilen", done: "Klart", failed: "Misslyckades",
    confirm: "Bekräfta", cancel: "Avbryt", ok: "Ja, kör",
    confirmUnlock: "Låsa upp bilen?", confirmEngine: "Starta motorn nu? Bilen går i 15 minuter. Se till att den står säkert och är låst.",
    heater: "Värmare", carStart: "Bilstart", timer: "Timer", clock: "Klockslag", minutes: "min",
    custom: "Egen tid", at: "Klockslag", repeat: "Upprepa", once: "Engångs", daily: "Dagligen",
    weekdays: "Vardagar", weekends: "Helger", scheduleIt: "Schemalägg", active: "Aktiva automationer",
    none: "Inga schemalagda åtgärder", in: "om", cancelJob: "Avbryt", scheduled: "Schemalagt",
    confirmEngineSched: "Schemalägg motorstart? Bilen startar av sig själv och går i 15 min. Se till att den står säkert.",
    next: "Nästa", days: "dagar", left: "kvar", open: "Öppen", closed: "Stängd", ok2: "OK",
    low: "Lågt", veryLow: "Mycket lågt", high: "Högt", problem: "Problem", normal: "Normalt",
    warnLimit: "Varnar vid", serviceSoon: "Service snart", serviceFine: "Ingen service nära",
    openMap: "Öppna karta", heading: "Riktning", reported: "Rapporterad av bilen", requests: "API-anrop idag",
    chooseCar: "Bil", unavailable: "Ej tillgänglig", doors: "Dörrar & fönster", allClosed: "Allt stängt",
    chargingTarget: "Mål", toGo: "kvar till mål", readyAt: "Klar kl", readyBy: "Klar kl", autoLead: "Auto (utetemp.)", wontStart: "startas inte", startsAt: "Startar ca",  outdoor: "Ute", noTemp: "Ingen utetemperatur vald", startBefore: "Starta", minBefore: "min före", history: "Historik", noHistory: "Ingen historik att visa än", hMin: "Lägst", hMax: "Högst", hNow: "Nu", leadLbl: "före", noWarn: "Inga varningar", warnCount: "varning(ar)",
  },
  en: {
    title: "Volvo", refresh: "Refresh", locked: "Locked", unlocked: "Unlocked", charging: "Charging",
    engineOn: "Engine running", controls: "Controls", schedule: "Automation", status: "Vehicle status",
    battery: "Battery & charging", range: "Range & fuel", driving: "Driving & statistics",
    service: "Service", tyres: "Tyres", warnings: "Warnings & fluids", location: "Location",
    connection: "Connection", allData: "All data", search: "Search…", noEntities: "No Volvo Plus entities found. Add the integration first.",
    lock: "Lock", unlock: "Unlock", flash: "Flash", honk: "Honk", honkFlash: "Honk + flash",
    heatOn: "Start heater", heatOff: "Stop heater", engOn: "Start car", engOff: "Stop engine",
    reduced: "Lock (reduced)", refreshAll: "Read car", done: "Done", failed: "Failed",
    confirm: "Confirm", cancel: "Cancel", ok: "Yes, do it",
    confirmUnlock: "Unlock the car?", confirmEngine: "Start the engine now? It runs for 15 minutes. Make sure the car is parked safely and locked.",
    heater: "Heater", carStart: "Car start", timer: "Timer", clock: "Clock time", minutes: "min",
    custom: "Custom", at: "Time", repeat: "Repeat", once: "Once", daily: "Daily",
    weekdays: "Weekdays", weekends: "Weekends", scheduleIt: "Schedule", active: "Active automations",
    none: "Nothing scheduled", in: "in", cancelJob: "Cancel", scheduled: "Scheduled",
    confirmEngineSched: "Schedule an engine start? The car will start by itself and run for 15 min. Make sure it is parked safely.",
    next: "Next", days: "days", left: "left", open: "Open", closed: "Closed", ok2: "OK",
    low: "Low", veryLow: "Very low", high: "High", problem: "Problem", normal: "Normal",
    warnLimit: "Warns at", serviceSoon: "Service soon", serviceFine: "No service near",
    openMap: "Open map", heading: "Heading", reported: "Reported by car", requests: "API requests today",
    chooseCar: "Car", unavailable: "Unavailable", doors: "Doors & windows", allClosed: "All closed",
    chargingTarget: "Target", toGo: "to target", readyAt: "Ready at", readyBy: "Ready by", autoLead: "Auto (outdoor temp.)", wontStart: "will not start", startsAt: "Starts about",  outdoor: "Outdoor", noTemp: "No outdoor temperature set", startBefore: "Start", minBefore: "min earlier", history: "History", noHistory: "No history to show yet", hMin: "Min", hMax: "Max", hNow: "Now", leadLbl: "earlier", noWarn: "No warnings", warnCount: "warning(s)",
  },
};

const CSS = `
:host{display:block;min-height:100%;color:#e8eef9;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
 --accent:#4cc9f0;--accent2:#7c5cff;--ok:#2ee6a6;--warn:#ffb020;--bad:#ff4d6d;--line:rgba(255,255,255,.14);
 --card:rgba(255,255,255,.055);--card2:rgba(255,255,255,.09)}
*{box-sizing:border-box}
.bg{min-height:100vh;padding:20px clamp(12px,3vw,40px) 60px;
 background:radial-gradient(1200px 600px at 10% -10%,rgba(124,92,255,.35),transparent 60%),
 radial-gradient(900px 600px at 100% 10%,rgba(76,201,240,.28),transparent 55%),
 radial-gradient(800px 500px at 50% 120%,rgba(46,230,166,.16),transparent 60%),#070b14}
header{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:0 auto 18px;max-width:1500px}
header h1{margin:0;font-size:clamp(22px,3.2vw,34px);font-weight:800;letter-spacing:.3px;
 background:linear-gradient(90deg,#fff,var(--accent));-webkit-background-clip:text;background-clip:text;color:transparent}
header .sp{flex:1}
.pill{display:inline-flex;align-items:center;gap:6px;padding:6px 12px;border-radius:999px;font-size:13px;font-weight:600;
 background:var(--card2);border:1px solid var(--line);backdrop-filter:blur(8px)}
.pill i{width:8px;height:8px;border-radius:50%;background:#7b8599;box-shadow:0 0 0 0 transparent}
.pill.ok i{background:var(--ok);box-shadow:0 0 10px var(--ok)}.pill.warn i{background:var(--warn);box-shadow:0 0 10px var(--warn)}
.pill.bad i{background:var(--bad);box-shadow:0 0 10px var(--bad)}.pill.info i{background:var(--accent);box-shadow:0 0 10px var(--accent)}
select,input{background:rgba(255,255,255,.08);border:1px solid var(--line);color:#fff;border-radius:12px;padding:9px 12px;font:inherit;outline:none}
select option{color:#000}
input:focus,select:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(76,201,240,.2)}
main{max-width:1500px;margin:0 auto;display:grid;gap:18px}
.card{position:relative;border-radius:24px;padding:18px 20px;background:var(--card);border:1px solid var(--line);
 backdrop-filter:blur(16px);box-shadow:0 10px 40px rgba(0,0,0,.35);overflow:hidden}
.card::before{content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;
 background:linear-gradient(135deg,rgba(255,255,255,.10),transparent 35%)}
.card h2{margin:0 0 14px;font-size:13px;letter-spacing:1.6px;text-transform:uppercase;color:#9fb0cc;font-weight:700;display:flex;align-items:center;gap:8px}
.card h2 ha-icon{--mdc-icon-size:18px;color:var(--accent)}
.hero{display:grid;grid-template-columns:1fr minmax(260px,1.4fr) 1fr;gap:10px;align-items:center;padding:26px 20px}
.hero .center{position:relative;display:grid;place-items:center;min-height:240px}
.hero .center::before{content:"";position:absolute;width:80%;height:55%;bottom:8%;border-radius:50%;
 background:radial-gradient(closest-side,rgba(76,201,240,.45),transparent);filter:blur(18px);animation:pulse 4s ease-in-out infinite}
.hero img{position:relative;width:100%;max-width:560px;filter:drop-shadow(0 22px 28px rgba(0,0,0,.6));animation:float 6s ease-in-out infinite}
.hero .carname{position:absolute;top:0;left:0;right:0;text-align:center;font-size:12px;letter-spacing:3px;color:#9fb0cc;text-transform:uppercase}
@keyframes float{50%{transform:translateY(-6px)}}@keyframes pulse{50%{opacity:.55;transform:scale(.94)}}
.gauge{position:relative;width:min(100%,250px);aspect-ratio:1;margin:0 auto}
.gauge svg{width:100%;height:100%;transform:rotate(135deg)}
.gauge .tr{fill:none;stroke:rgba(255,255,255,.1);stroke-width:12;stroke-linecap:round;stroke-dasharray:75 100}
.gauge .fg{fill:none;stroke-width:12;stroke-linecap:round;stroke-dasharray:0 100;transition:stroke-dasharray 1s cubic-bezier(.2,.8,.2,1),stroke .4s;
 filter:drop-shadow(0 0 8px currentColor)}
.gauge .inner{position:absolute;inset:0;display:grid;place-content:center;text-align:center}
.gauge .big{font-size:clamp(34px,5vw,54px);font-weight:800;line-height:1;font-variant-numeric:tabular-nums}
.gauge .big small{font-size:.4em;font-weight:600;color:#9fb0cc;margin-left:3px}
.gauge .lbl{margin-top:6px;font-size:12px;letter-spacing:2px;text-transform:uppercase;color:#9fb0cc}
.gauge .sub{margin-top:4px;font-size:13px;color:#c9d6ee}
.strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-top:6px}
.stat{padding:12px 14px;border-radius:16px;background:var(--card);border:1px solid var(--line)}
.stat b{display:block;font-size:20px;font-variant-numeric:tabular-nums}.stat span{font-size:11px;letter-spacing:1.3px;text-transform:uppercase;color:#9fb0cc}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:12px}
.tile{position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;min-height:104px;padding:14px 8px;
 border-radius:20px;border:1px solid var(--line);background:linear-gradient(160deg,var(--card2),rgba(255,255,255,.02));color:#fff;
 font:inherit;font-size:13px;font-weight:600;cursor:pointer;transition:transform .15s,box-shadow .25s,border-color .25s;overflow:hidden}
.tile ha-icon{--mdc-icon-size:30px;color:var(--accent);transition:color .25s}
.tile:hover{transform:translateY(-3px);border-color:var(--accent);box-shadow:0 10px 30px rgba(76,201,240,.25)}
.tile:active{transform:scale(.96)}
.tile.hot ha-icon{color:var(--warn)}.tile.hot:hover{border-color:var(--warn);box-shadow:0 10px 30px rgba(255,176,32,.25)}
.tile.danger ha-icon{color:var(--bad)}.tile.danger:hover{border-color:var(--bad);box-shadow:0 10px 30px rgba(255,77,109,.25)}
.tile.on{border-color:var(--ok);box-shadow:0 0 0 1px var(--ok) inset,0 0 26px rgba(46,230,166,.25)}
.tile.busy{pointer-events:none;opacity:.7}.tile.busy ha-icon{animation:spin 1s linear infinite}
.tile.ok ha-icon{color:var(--ok)}.tile.err ha-icon{color:var(--bad)}
@keyframes spin{to{transform:rotate(360deg)}}
.cols2{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:18px;align-items:start}
.sched{display:grid;gap:12px}
.tabs{display:inline-flex;padding:4px;border-radius:14px;background:rgba(255,255,255,.07);border:1px solid var(--line);gap:4px}
.tabs button{border:0;background:transparent;color:#b6c4de;padding:8px 14px;border-radius:10px;font:inherit;font-weight:600;cursor:pointer}
.tabs button.on{background:linear-gradient(90deg,var(--accent2),var(--accent));color:#fff;box-shadow:0 4px 18px rgba(124,92,255,.45)}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{padding:9px 14px;border-radius:999px;border:1px solid var(--line);background:rgba(255,255,255,.06);color:#fff;font:inherit;font-weight:600;cursor:pointer;transition:.2s}
.chip.on{border-color:var(--accent);background:rgba(76,201,240,.2);box-shadow:0 0 16px rgba(76,201,240,.3)}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.go{border:0;border-radius:14px;padding:11px 18px;font:inherit;font-weight:700;color:#04101f;cursor:pointer;
 background:linear-gradient(90deg,var(--accent),var(--ok));box-shadow:0 6px 24px rgba(76,201,240,.35);transition:.2s}
.go:hover{transform:translateY(-2px)}.go:disabled{opacity:.5;pointer-events:none}
.ghost{border:1px solid var(--line);background:rgba(255,255,255,.07);color:#fff;border-radius:12px;padding:8px 14px;font:inherit;cursor:pointer}
.jobs{display:grid;gap:10px}
.job{display:flex;align-items:center;gap:12px;padding:12px 14px;border-radius:16px;background:rgba(255,255,255,.06);border:1px solid var(--line)}
.job ha-icon{color:var(--warn);--mdc-icon-size:26px}.job .meta{flex:1;min-width:0}.job .meta b{display:block}
.job .meta span{font-size:12px;color:#9fb0cc}.job .cd{font-size:22px;font-weight:800;font-variant-numeric:tabular-nums;color:var(--accent)}
.empty{color:#7e8da8;font-size:14px;padding:6px 2px}
.kv{display:grid;gap:2px}.kv .r{display:flex;justify-content:space-between;gap:12px;padding:9px 2px;border-bottom:1px solid rgba(255,255,255,.07);font-size:14px}
.kv .r:last-child{border:0}.kv .r span:first-child{color:#a9b8d2}.kv .r span:last-child{font-weight:600;text-align:right;font-variant-numeric:tabular-nums}
.bar{height:10px;border-radius:99px;background:rgba(255,255,255,.1);overflow:hidden;margin:6px 0 14px}
.bar i{display:block;height:100%;width:0;border-radius:99px;background:var(--ok);transition:width 1s,background .4s;box-shadow:0 0 12px currentColor}
.barhead{display:flex;justify-content:space-between;font-size:13px;color:#c9d6ee}.barhead b{color:#fff}
svg.car{width:100%;max-width:300px;margin:0 auto;display:block}
.car .body{fill:rgba(255,255,255,.04);stroke:rgba(255,255,255,.35);stroke-width:2}
.car .glass{fill:rgba(76,201,240,.12);stroke:rgba(76,201,240,.4);stroke-width:1.5}
.car .part{fill:rgba(255,255,255,.05);stroke:rgba(46,230,166,.6);stroke-width:2;transition:.3s}
.car .part.on{fill:rgba(255,176,32,.45);stroke:var(--warn);filter:drop-shadow(0 0 6px var(--warn))}
.car .tyre{fill:rgba(255,255,255,.1);stroke:rgba(46,230,166,.7);stroke-width:2;transition:.3s}
.car .tyre.on{fill:rgba(255,77,109,.55);stroke:var(--bad);filter:drop-shadow(0 0 8px var(--bad))}
.car text{fill:#cfe0ff;font-size:11px;text-anchor:middle}
.tyregrid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.tyre-c{padding:14px;border-radius:18px;text-align:center;background:rgba(255,255,255,.06);border:1px solid var(--line)}
.tyre-c b{display:block;font-size:18px;margin-top:4px}.tyre-c small{color:#9fb0cc}.tyre-c.bad{border-color:var(--bad);box-shadow:0 0 22px rgba(255,77,109,.3)}
.tyre-c.ok b{color:var(--ok)}.tyre-c.bad b{color:var(--bad)}
.chipsw{display:flex;flex-wrap:wrap;gap:8px}.chipsw .pill{font-weight:500}
.map{width:100%;height:240px;border:0;border-radius:18px;filter:invert(.92) hue-rotate(180deg) saturate(.8) brightness(.95)}
.compass{width:54px;height:54px;border-radius:50%;border:2px solid var(--line);display:grid;place-items:center;position:relative}
.compass ha-icon{transition:transform 1s;color:var(--accent)}
details summary{cursor:pointer;list-style:none;font-weight:700;letter-spacing:1.6px;text-transform:uppercase;font-size:13px;color:#9fb0cc}
.tbl{width:100%;border-collapse:collapse;margin-top:12px;font-size:13px}
.tbl td{padding:8px 6px;border-bottom:1px solid rgba(255,255,255,.07)}.tbl td:last-child{text-align:right;font-weight:600}
.tbl td small{display:block;color:#7e8da8}
.modal{position:fixed;inset:0;display:none;place-items:center;background:rgba(3,6,14,.7);backdrop-filter:blur(6px);z-index:50}
.modal.show{display:grid}.modal .box{width:min(92vw,420px);padding:24px;border-radius:24px;background:#0e1626;border:1px solid var(--line);
 box-shadow:0 30px 80px rgba(0,0,0,.6);display:grid;gap:18px}
.modal p{margin:0;font-size:16px;line-height:1.5}
.toast{position:fixed;left:50%;bottom:28px;transform:translate(-50%,40px);opacity:0;padding:12px 20px;border-radius:14px;background:#0e1626;
 border:1px solid var(--line);font-weight:600;z-index:60;transition:.3s;box-shadow:0 14px 40px rgba(0,0,0,.5)}
.toast.show{transform:translate(-50%,0);opacity:1}.toast.ok{border-color:var(--ok)}.toast.err{border-color:var(--bad)}
@media(max-width:900px){.hero{grid-template-columns:1fr 1fr}.hero .center{grid-column:1/-1;order:-1}}
@media(max-width:520px){.grid,.cols2{grid-template-columns:1fr}}
.stack{display:grid;gap:14px}
.cm{container-type:inline-size;color:#e8eef9}
.cm .card{background:linear-gradient(160deg,#111b31,#0a1120)}
.cm .cols2,.cm .grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}
.compact .card{padding:12px 14px;border-radius:18px}.compact .hero{padding:14px 10px}.compact .tile{min-height:84px}
@container (max-width:520px){.gauge .big{font-size:30px}.gauge .lbl{font-size:10px;letter-spacing:1px}.gauge .sub{font-size:11px}.gauge{width:100%}.hero{padding:16px 8px}}
.hchips{display:flex;gap:8px;flex-wrap:wrap;justify-content:space-between;margin-bottom:12px}
.hhead{font-size:15px;font-weight:700;min-height:22px;margin:4px 2px 8px;font-variant-numeric:tabular-nums}
.hchart svg{width:100%;height:auto;display:block;touch-action:none}
.hchart .gl{stroke:rgba(255,255,255,.1);stroke-width:1}.hchart text{fill:#8fa0bd;font-size:10px}
.hsum{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:10px}
.simple{display:grid;grid-template-columns:1.15fr 1fr;gap:20px;align-items:center;padding:22px}
.simple .s-img{width:100%;filter:drop-shadow(0 18px 24px rgba(0,0,0,.6))}
.simple .s-bat{font-size:64px;font-weight:800;line-height:1;font-variant-numeric:tabular-nums}.simple .s-bat small{font-size:.38em;color:#9fb0cc;margin-left:4px}
.simple .s-meta{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:10px 0 4px}
.simple .tiles{grid-template-columns:1fr 1fr}.simple .tile{min-height:120px;font-size:16px}.simple .tile ha-icon{--mdc-icon-size:42px}
@container (max-width:560px){.simple{grid-template-columns:1fr}}
@container (max-width:720px){.hero{grid-template-columns:1fr 1fr}.hero .center{grid-column:1/-1;order:-1;min-height:180px}}
`;

const el = (tag, props = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") e.className = v;
    else if (k === "html") e.innerHTML = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v);
  }
  for (const kid of kids.flat()) if (kid != null) e.append(kid);
  return e;
};
const icon = (name) => el("ha-icon", { icon: name });
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
// Same lookup as the backend (schedule_logic.auto_lead_minutes): coldest limit first, "temp <= limit".
const DEFAULT_TABLE = [[-20, 60], [-15, 50], [-10, 40], [-5, 30], [0, 25], [5, 20], [10, 15], [15, 10]];
const autoLead = (c, table) => {
  if (c == null) return 25;
  const t = table?.length ? table : DEFAULT_TABLE;
  for (const [limit, minutes] of t) if (c <= limit) return minutes;
  return t[t.length - 1][1];
};

const CONTROLS = [
  { id: "lock", key: "lock", svc: ["lock", "lock"], label: "lock", icon: "mdi:car-door-lock", cls: "" },
  { id: "unlock", key: "lock", svc: ["lock", "unlock"], label: "unlock", icon: "mdi:car-door-lock-open", cls: "hot", confirm: "confirmUnlock" },
  { id: "flash", key: "flash", label: "flash", icon: "mdi:car-light-high", cls: "" },
  { id: "honk", key: "honk", label: "honk", icon: "mdi:bullhorn", cls: "hot" },
  { id: "honk_flash", key: "honk_flash", label: "honkFlash", icon: "mdi:car-emergency", cls: "hot" },
  { id: "heat_on", key: "climatization_start", label: "heatOn", icon: "mdi:fire", cls: "hot" },
  { id: "heat_off", key: "climatization_stop", label: "heatOff", icon: "mdi:snowflake-melt", cls: "" },
  { id: "eng_on", key: "engine_start", label: "engOn", icon: "mdi:engine", cls: "hot", confirm: "confirmEngine" },
  { id: "eng_off", key: "engine_stop", label: "engOff", icon: "mdi:engine-off", cls: "danger" },
  { id: "reduced", key: "lock_reduced_guard", label: "reduced", icon: "mdi:shield-lock", cls: "" },
  { id: "refresh", key: "refresh", label: "refreshAll", icon: "mdi:refresh", cls: "" },
];

const CARDS = {
  battery: ["battery_charge_level", "target_battery_charge_level", "charging_status", "charger_connection_status", "charging_type",
    "charging_power", "charging_power_status", "charging_current_limit", "estimated_charging_time", "battery_capacity",
    "average_energy_consumption_charge", "electric_range"],
  range: ["distance_to_empty_battery", "distance_to_empty_tank", "fuel_amount", "average_fuel_consumption",
    "average_fuel_consumption_automatic", "average_energy_consumption", "average_energy_consumption_automatic"],
  driving: ["odometer", "trip_meter_automatic", "trip_meter_manual", "average_speed", "average_speed_automatic", "engine_status"],
  connection: ["availability", "api_requests", "next_scheduled_action"],
};
const DOORS = ["door_front_left", "door_front_right", "door_rear_left", "door_rear_right", "hood", "tailgate", "tank_lid",
  "window_front_left", "window_front_right", "window_rear_left", "window_rear_right", "sunroof"];
const TYRES = [["tire_front_left", "FL"], ["tire_front_right", "FR"], ["tire_rear_left", "RL"], ["tire_rear_right", "RR"]];

class VolvoPlusBase extends HTMLElement {
  get _cardMode() { return false; }
  get _loc() { return this.lang === "sv" ? "sv-SE" : "en-GB"; }
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._device = null;
    this._built = false;
    this._jobsSig = "";
    this._mapSig = "";
    this._sched = { climatization: { mode: "timer", min: 20 }, engine: { mode: "timer", min: 10 } };
  }

  set hass(h) {
    this._hass = h;
    let pref = "auto";
    try { pref = localStorage.getItem("volvo_plus_lang") || "auto"; } catch (e) { /* ignore */ }
    this._pref = pref;
    const forced = this._cfg?.language;
    this.lang = forced in T ? forced : pref in T ? pref : ((h.language || "en").startsWith("sv") ? "sv" : "en");
    if (this._builtLang && this._builtLang !== this.lang) this._built = false;
    this.t = T[this.lang];
    if (!this._index(h)) return;
    if (!this._built) this._build();
    this._update();
  }
  set narrow(_) {}
  set panel(_) {}
  set route(_) {}

  connectedCallback() { this._tick = setInterval(() => this._tickCountdown(), 1000); }
  disconnectedCallback() { clearInterval(this._tick); }

  /* ---------- entity discovery ---------- */
  _index(h) {
    if (this._entsRef !== h.entities) {
      this._entsRef = h.entities;
      const byDev = {};
      for (const [id, e] of Object.entries(h.entities || {})) {
        if (e.platform !== DOMAIN) continue;
        const d = e.device_id || "_";
        (byDev[d] ||= { all: [], keys: {} }).all.push(id);
        if (e.translation_key) byDev[d].keys[e.translation_key] = id;
      }
      this._byDev = byDev;
    }
    const devs = Object.keys(this._byDev || {});
    if (!devs.length) {
      if (!this._built) this.shadowRoot.innerHTML = `<style>${CSS}</style><div class="bg"><div class="card" style="max-width:600px;margin:60px auto">${(this.t || T.en).noEntities}</div></div>`;
      return false;
    }
    if (!this._device || !devs.includes(this._device)) { this._device = this._cfg?.device_id && devs.includes(this._cfg.device_id) ? this._cfg.device_id : devs[0]; this._built = false; }
    return true;
  }
  get ents() { return this._byDev[this._device]; }
  st(key) { const id = this.ents.keys[key]; return id ? this._hass.states[id] : undefined; }
  val(key) { const s = this.st(key); return s && !["unavailable", "unknown"].includes(s.state) ? s.state : null; }
  num(key) { const v = this.val(key); const n = v == null ? NaN : parseFloat(v); return Number.isNaN(n) ? null : n; }
  fmt(key) {
    const s = this.st(key);
    if (!s) return "—";
    if (["unavailable", "unknown"].includes(s.state)) return "—";
    if (this._hass.formatEntityState) { try { return this._hass.formatEntityState(s); } catch (e) { /* fall through */ } }
    return s.state + (s.attributes.unit_of_measurement ? " " + s.attributes.unit_of_measurement : "");
  }
  label(key) {
    const s = this.st(key); if (!s) return key;
    let n = s.attributes.friendly_name || key;
    const dn = this._hass.devices?.[this._device]?.name_by_user || this._hass.devices?.[this._device]?.name;
    if (dn && n.startsWith(dn)) n = n.slice(dn.length).trim();
    return n;
  }
  deviceName() { const d = this._hass.devices?.[this._device]; return d?.name_by_user || d?.name || "Volvo"; }

  /* ---------- UI build (once) ---------- */
  _wanted() {
    if (!this._cardMode) return ["hero", "strip", "controls", "schedule", "jobs", "grid", "history", "alldata"];
    const c = this._cfg || {};
    const list = c.sections || (c.section ? [c.section] : ["hero", "strip"]);
    const alias = { scheduler: ["schedule", "jobs"], overview: ["pills", "hero", "strip"], vehicle: ["status"] };
    return list.flatMap((k) => alias[k] || [k]);
  }

  _build() {
    this._built = true; this._builtLang = this.lang;
    const t = this.t, root = this.shadowRoot, cardMode = this._cardMode;
    this._refs = {}; this._rows = {}; this._tiles = {}; this._hintFns = [];
    root.innerHTML = `<style>${CSS}</style>`;
    const bg = el("div", { class: cardMode ? "cm" + (this._cfg?.compact ? " compact" : "") : "bg" });
    if (this._cfg?.accent) bg.style.setProperty("--accent", this._cfg.accent);
    root.append(bg);

    const B = {
      pills: () => (this._refs.pills = el("div", { class: "row" })),
      hero: () => {
        const g1 = this._gauge("g1", "#2ee6a6"), g2 = this._gauge("g2", "#4cc9f0");
        this._refs.img = el("img", { alt: "" });
        this._refs.carname = el("div", { class: "carname" });
        return el("section", { class: "card hero" }, g1, el("div", { class: "center" }, this._refs.carname, this._refs.img), g2);
      },
      strip: () => (this._refs.strip = el("div", { class: "strip" })),
      controls: () => {
        const tiles = el("div", { class: "tiles" }), only = this._cfg?.controls;
        for (const c of CONTROLS) {
          if (only && !only.includes(c.id)) continue;
          const tile = this._mkTile(c.id); if (tile) tiles.append(tile);
        }
        return tiles.children.length ? this._card("mdi:gamepad-variant", t.controls, tiles) : null;
      },
      heater: () => this.ents.keys.climatization_start ? this._schedCard("climatization", "mdi:fire", t.heater, "climatization-start", [10, 20, 30, 45, 60], 25) : null,
      car_start: () => this.ents.keys.engine_start ? this._schedCard("engine", "mdi:engine", t.carStart, "engine-start", [5, 10, 15, 30, 60], 10) : null,
      schedule: () => {
        const cols = el("div", { class: "cols2" });
        for (const k of ["heater", "car_start"]) { const n = B[k](); if (n) cols.append(n); }
        return cols.children.length ? this._card("mdi:robot", t.schedule, cols) : null;
      },
      jobs: () => { this._refs.jobs = el("div", { class: "jobs" }); return this._card("mdi:timer-sand", t.active, this._refs.jobs); },
      simple: () => {
        const r = this._refs;
        r.sImg = el("img", { class: "s-img", alt: "" }); r.sBat = el("div", { class: "s-bat" }); r.sRange = el("span", { class: "pill info" }, el("i"), el("span"));
        r.sLock = el("span", { class: "pill" }, el("i"), el("span"));
        const tiles = el("div", { class: "tiles" });
        for (const id of ["lock", "unlock", "heat_on", "heat_off", "flash"]) { const x = this._mkTile(id); if (x) tiles.append(x); }
        return el("section", { class: "card simple" }, el("div", {}, r.sImg, r.sBat, el("div", { class: "s-meta" }, r.sLock, r.sRange)), tiles);
      },
      history: () => this._historyCard(),
      status: () => this._carStatusCard(),
      battery: () => this._kvCard("mdi:battery-charging", t.battery, "battery"),
      range: () => this._kvCard("mdi:gas-station", t.range, "range"),
      driving: () => this._kvCard("mdi:speedometer", t.driving, "driving"),
      service: () => this._serviceCard(),
      tyres: () => this._tyreCard(),
      warnings: () => this._warnCard(),
      location: () => this._locationCard(),
      connection: () => this._kvCard("mdi:cloud-check", t.connection, "connection"),
      grid: () => {
        const g = el("div", { class: "grid" });
        for (const k of ["status", "battery", "range", "driving", "service", "tyres", "warnings", "location", "connection"]) { const n = B[k](); if (n) g.append(n); }
        return g;
      },
      alldata: () => {
        this._refs.search = el("input", { placeholder: t.search, oninput: () => this._filterAll() });
        this._refs.all = el("tbody");
        return el("section", { class: "card" }, el("details", { ontoggle: () => this._updateAll() }, el("summary", {}, `${t.allData} (${this.ents.all.length})`),
          el("div", { style: "margin-top:12px" }, this._refs.search), el("table", { class: "tbl" }, this._refs.all)));
      },
    };

    const out = cardMode ? el("div", { class: "stack" }) : el("main");
    if (!cardMode) {
      const sel = el("select", { onchange: (e) => { this._device = e.target.value; this._built = false; this._build(); this._update(); } });
      for (const d of Object.keys(this._byDev)) sel.append(el("option", { value: d }, this._hass.devices?.[d]?.name || d));
      sel.value = this._device;
      const langSel = el("select", { title: "Language / Språk", onchange: (e) => {
        try { localStorage.setItem("volvo_plus_lang", e.target.value); } catch (x) { /* ignore */ }
        this.hass = this._hass; this._update(); } },
        el("option", { value: "auto" }, "🌐 Auto"), el("option", { value: "sv" }, "🇸🇪 Svenska"), el("option", { value: "en" }, "🇬🇧 English"));
      langSel.value = this._pref;
      bg.append(el("header", {}, el("h1", {}, this.deviceName()), B.pills(), el("div", { class: "sp" }),
        Object.keys(this._byDev).length > 1 ? sel : null, langSel));
    }
    for (const k of this._wanted()) {
      if (!cardMode && k === "pills") continue;
      const n = B[k]?.(); if (n) out.append(n);
    }
    bg.append(out);

    // modal + toast live outside the (contained) wrapper so position:fixed works
    this._refs.modal = el("div", { class: "modal" });
    this._refs.toast = el("div", { class: "toast" });
    root.append(this._refs.modal, this._refs.toast);
    this._jobsSig = ""; this._mapSig = "";
  }

  _mkTile(id) {
    const c = CONTROLS.find((x) => x.id === id);
    if (!c || !this.ents.keys[c.key]) return null;
    const tile = el("button", { class: `tile ${c.cls}`, onclick: () => this._press(c) }, icon(c.icon), el("span", {}, this.t[c.label]));
    this._tiles[c.id] = tile;
    return tile;
  }

  _outTemp(entityId) {
    const s = entityId ? this._hass.states[entityId] : null; if (!s) return null;
    const weather = entityId.startsWith("weather.");
    const v = parseFloat(weather ? s.attributes.temperature : s.state); if (Number.isNaN(v)) return null;
    const unit = weather ? s.attributes.temperature_unit : s.attributes.unit_of_measurement;
    return unit === "°F" ? ((v - 32) * 5) / 9 : v;
  }

  _card(ic, title, ...body) { return el("section", { class: "card" }, el("h2", {}, icon(ic), title), body); }

  _gauge(id, color) {
    const wrap = el("div", { class: "gauge" });
    wrap.innerHTML = `<svg viewBox="0 0 100 100"><circle class="tr" cx="50" cy="50" r="42" pathLength="100"/>
      <circle class="fg" cx="50" cy="50" r="42" pathLength="100" style="color:${color};stroke:${color}"/></svg>
      <div class="inner"><div class="big"></div><div class="lbl"></div><div class="sub"></div></div>`;
    this._refs[id] = { fg: wrap.querySelector(".fg"), big: wrap.querySelector(".big"), lbl: wrap.querySelector(".lbl"), sub: wrap.querySelector(".sub") };
    return wrap;
  }

  _kvCard(ic, title, group) {
    const kv = el("div", { class: "kv" });
    this._rows[group] = {};
    for (const key of CARDS[group]) {
      if (!this.ents.keys[key]) continue;
      const v = el("span", {}, "—");
      kv.append(el("div", { class: "r" }, el("span", {}, this.label(key)), v));
      this._rows[group][key] = v;
    }
    const card = this._card(ic, title, kv);
    if (!Object.keys(this._rows[group]).length) card.style.display = "none";
    return card;
  }

  _carStatusCard() {
    const svg = `<svg class="car" viewBox="0 0 220 420">
      <path class="body" d="M110 18C160 18 180 40 182 92L186 330C186 386 160 404 110 404C60 404 34 386 34 330L38 92C40 40 60 18 110 18Z"/>
      <path class="glass" d="M62 122Q110 102 158 122L150 162Q110 152 70 162Z"/><path class="glass" d="M70 288Q110 298 150 288L158 322Q110 336 62 322Z"/>
      <rect class="glass" x="68" y="166" width="84" height="118" rx="14"/>
      <rect class="part" data-k="hood" x="54" y="28" width="112" height="84" rx="22"/>
      <rect class="part" data-k="tailgate" x="54" y="338" width="112" height="56" rx="18"/>
      <rect class="part" data-k="sunroof" x="84" y="180" width="52" height="56" rx="10"/>
      <rect class="part" data-k="door_front_left" x="30" y="150" width="14" height="62" rx="5"/>
      <rect class="part" data-k="door_rear_left" x="30" y="216" width="14" height="64" rx="5"/>
      <rect class="part" data-k="door_front_right" x="176" y="150" width="14" height="62" rx="5"/>
      <rect class="part" data-k="door_rear_right" x="176" y="216" width="14" height="64" rx="5"/>
      <rect class="part" data-k="window_front_left" x="50" y="156" width="10" height="50" rx="4"/>
      <rect class="part" data-k="window_rear_left" x="50" y="222" width="10" height="50" rx="4"/>
      <rect class="part" data-k="window_front_right" x="160" y="156" width="10" height="50" rx="4"/>
      <rect class="part" data-k="window_rear_right" x="160" y="222" width="10" height="50" rx="4"/>
      <rect class="tyre" data-k="tire_front_left" x="14" y="62" width="18" height="48" rx="6"/>
      <rect class="tyre" data-k="tire_front_right" x="188" y="62" width="18" height="48" rx="6"/>
      <rect class="tyre" data-k="tire_rear_left" x="14" y="296" width="18" height="48" rx="6"/>
      <rect class="tyre" data-k="tire_rear_right" x="188" y="296" width="18" height="48" rx="6"/>
      <text x="110" y="222" class="lockicon" font-size="22">🔒</text></svg>`;
    const wrap = el("div", { html: svg });
    this._refs.carsvg = wrap;
    this._refs.doorsum = el("div", { class: "chipsw", style: "margin-top:10px;justify-content:center" });
    return this._card("mdi:car-side", this.t.status, wrap, this._refs.doorsum);
  }

  _serviceCard() {
    const t = this.t;
    this._refs.svc = {
      pill: el("div", { class: "pill" }, el("i"), el("span")),
      days: this._bar(t.service + " · " + t.days), km: this._bar("km"),
      kv: el("div", { class: "kv" }),
    };
    return this._card("mdi:wrench-clock", t.service, this._refs.svc.pill, el("div", { style: "height:14px" }),
      this._refs.svc.days.wrap, this._refs.svc.km.wrap, this._refs.svc.kv);
  }
  _bar(title) {
    const head = el("div", { class: "barhead" }, el("span", {}, title), el("b", {}, "—"));
    const fill = el("i"); const bar = el("div", { class: "bar" }, fill);
    return { wrap: el("div", {}, head, bar), val: head.querySelector("b"), fill };
  }

  _tyreCard() {
    const grid = el("div", { class: "tyregrid" }); this._refs.tyres = {};
    for (const [key, pos] of TYRES) {
      if (!this.ents.keys[key]) continue;
      const b = el("b", {}, "—");
      const c = el("div", { class: "tyre-c" }, el("small", {}, pos), b);
      this._refs.tyres[key] = { c, b }; grid.append(c);
    }
    const card = this._card("mdi:tire", this.t.tyres, grid);
    if (!Object.keys(this._refs.tyres).length) card.style.display = "none";
    return card;
  }

  _warnCard() {
    this._refs.warnHead = el("div", { class: "pill ok", style: "margin-bottom:12px" }, el("i"), el("span"));
    this._refs.warnList = el("div", { class: "chipsw" });
    this._warnKeys = Object.keys(this.ents.keys).filter((k) => k.endsWith("_warning") && k !== "service_warning");
    return this._card("mdi:alert-circle-outline", this.t.warnings, this._refs.warnHead, this._refs.warnList);
  }

  _locationCard() {
    const t = this.t;
    this._refs.mapbox = el("div"); this._refs.locKv = el("div", { class: "kv", style: "margin-top:12px" });
    this._refs.compass = icon("mdi:navigation");
    const card = this._card("mdi:map-marker", t.location, this._refs.mapbox, this._refs.locKv);
    if (!this.ents.keys.location) card.style.display = "none";
    return card;
  }

  _schedCard(group, ic, title, action, quick, defLead) {
    const t = this.t, S = this._sched[group], refs = {};
    const tabs = el("div", { class: "tabs" });
    const bTimer = el("button", { class: "on", onclick: () => setMode("timer") }, t.timer);
    const bClock = el("button", { onclick: () => setMode("clock") }, t.clock);
    const bReady = el("button", { onclick: () => setMode("ready") }, t.readyBy);
    tabs.append(bTimer, bClock, bReady);
    const chips = el("div", { class: "chips" });
    const custom = el("input", { type: "number", min: "1", max: "10080", placeholder: t.custom, style: "width:110px",
      oninput: () => { S.min = parseFloat(custom.value) || null; markChips(); } });
    const chipEls = quick.map((m) => el("button", { class: "chip", onclick: () => { S.min = m; custom.value = ""; markChips(); } }, `${m} ${t.minutes}`));
    chips.append(...chipEls, custom);
    const timerBox = el("div", {}, chips);
    const time = el("input", { type: "time", value: "06:45" });
    const rep = el("select", {}, ...[["none", t.once], ["daily", t.daily], ["weekdays", t.weekdays], ["weekends", t.weekends]].map(([v, l]) => el("option", { value: v }, l)));
    const atLbl = el("label", {}, t.at + " ");
    const lead = el("input", { type: "number", min: "1", max: "360", value: String(defLead || 20), style: "width:80px" });
    const auto = el("input", { type: "checkbox", onchange: () => { lead.disabled = auto.checked; hintFn(); } });
    const hint = el("div", { class: "empty", style: "display:none;flex-basis:100%" });
    const leadBox = el("span", { class: "row", style: "gap:6px;display:none" }, el("label", {}, t.startBefore), lead, el("label", {}, t.minBefore),
      el("label", { class: "row", style: "gap:4px;margin-left:6px" }, auto, t.autoLead), hint);
    const hintFn = () => {
      if (S.mode !== "ready" || !auto.checked) { hint.style.display = "none"; return; }
      const at = this.st("next_scheduled_action")?.attributes || {}, c = this._outTemp(at.outdoor_entity), m = autoLead(c, at[`lead_table_${group}`]);
      const limit = at[`max_temp_${group}`];
      hint.textContent = c == null ? `${t.noTemp} · ~${m} ${t.minutes}`
        : limit != null && c > limit ? `${t.outdoor} ${c.toFixed(0)} °C > ${limit} °C → ${t.wontStart}`
        : `${t.outdoor} ${c.toFixed(0)} °C → ~${m} ${t.minutes}`;
      hint.style.display = "";
    };
    this._hintFns.push(hintFn);
    const clockBox = el("div", { class: "row", style: "display:none" }, atLbl, time, leadBox, el("label", {}, t.repeat + " "), rep);
    const go = el("button", { class: "go", onclick: () => submit() }, `${t.scheduleIt}`);
    function markChips() { chipEls.forEach((c, i) => c.classList.toggle("on", S.min === quick[i])); }
    const setMode = (m) => {
      S.mode = m; bTimer.classList.toggle("on", m === "timer"); bClock.classList.toggle("on", m === "clock"); bReady.classList.toggle("on", m === "ready");
      timerBox.style.display = m === "timer" ? "" : "none"; clockBox.style.display = m === "timer" ? "none" : "";
      leadBox.style.display = m === "ready" ? "" : "none"; if (typeof hintFn === "function") hintFn(); atLbl.textContent = (m === "ready" ? t.readyBy : t.at) + " ";
    };
    const submit = async () => {
      const data = { device_id: this._device, action };
      if (S.mode === "timer") { if (!S.min) return this._toast(t.failed, "err"); data.in_minutes = S.min; }
      else { data.at = time.value; data.repeat = rep.value; if (S.mode === "ready") { if (auto.checked) data.auto_lead = true; else data.lead_minutes = parseFloat(lead.value) || 0; } }
      if (action === "engine-start" && !(await this._confirm(t.confirmEngineSched))) return;
      try { await this._hass.callService(DOMAIN, "schedule_action", data); this._toast(t.scheduled, "ok"); }
      catch (e) { this._toast(e.message || t.failed, "err"); }
    };
    markChips(); setMode(S.mode);
    return this._card(ic, title, el("div", { class: "sched" }, tabs, timerBox, clockBox, el("div", {}, go)));
  }

  /* ---------- history ---------- */
  _historyCard() {
    const t = this.t;
    const keys = ["battery_charge_level", "distance_to_empty_battery", "distance_to_empty_tank", "fuel_amount", "average_energy_consumption",
      "average_fuel_consumption", "odometer"].filter((k) => this.ents.keys[k]);
    if (!keys.length) return null;
    const H = (this._hist = { metric: keys.includes(this._cfg?.metric) ? this._cfg.metric : keys[0], range: Number(this._cfg?.range_hours) || 24, cache: {}, last: 0 });
    const mChips = el("div", { class: "chips" }), rChips = el("div", { class: "chips" });
    const mark = () => {
      [...mChips.children].forEach((c, i) => c.classList.toggle("on", keys[i] === H.metric));
      [...rChips.children].forEach((c, i) => c.classList.toggle("on", RANGES[i][0] === H.range));
    };
    const RANGES = [[24, "24 h"], [168, "7 d"], [720, "30 d"]];
    keys.forEach((k) => mChips.append(el("button", { class: "chip", onclick: () => { H.metric = k; mark(); this._loadHistory(); } }, this.label(k))));
    RANGES.forEach(([h, l]) => rChips.append(el("button", { class: "chip", onclick: () => { H.range = h; mark(); this._loadHistory(); } }, l)));
    this._refs.hhead = el("div", { class: "hhead" }); this._refs.hchart = el("div", { class: "hchart" }); this._refs.hsum = el("div", { class: "hsum" });
    mark();
    return this._card("mdi:chart-line", t.history, el("div", { class: "hchips" }, mChips, rChips), this._refs.hhead, this._refs.hchart, this._refs.hsum);
  }

  _maybeHistory() {
    const H = this._hist; if (!H || !this._refs.hchart) return;
    if (Date.now() - H.last > 300000) this._loadHistory();
  }

  async _loadHistory() {
    const H = this._hist, id = this.ents.keys[H.metric]; if (!id) return;
    H.last = Date.now();
    const ck = `${H.metric}|${H.range}`, hit = H.cache[ck];
    if (hit && Date.now() - hit.at < 300000) { this._drawHistory(hit.pts); return; }
    const end = new Date(), start = new Date(end - H.range * 3600e3);
    let res;
    try {
      res = await this._hass.callWS({ type: "history/history_during_period", start_time: start.toISOString(), end_time: end.toISOString(),
        entity_ids: [id], include_start_time_state: true, significant_changes_only: false, minimal_response: true, no_attributes: true });
    } catch (e) { this._drawHistory(null); return; }
    let pts = (res?.[id] || []).map((r) => {
      const ts = r.lu != null ? r.lu * 1000 : r.last_updated ? Date.parse(r.last_updated) : r.lc != null ? r.lc * 1000 : start.getTime();
      return [Math.max(ts, start.getTime()), parseFloat(r.s ?? r.state)];
    }).filter((x) => Number.isFinite(x[0]) && Number.isFinite(x[1]));
    if (pts.length) pts.push([end.getTime(), pts[pts.length - 1][1]]);
    if (pts.length > 260) { const step = pts.length / 260; pts = Array.from({ length: 260 }, (_, i) => pts[Math.floor(i * step)]).concat([pts[pts.length - 1]]); }
    H.cache[ck] = { at: Date.now(), pts };
    if (ck === `${H.metric}|${H.range}`) this._drawHistory(pts);
  }

  _drawHistory(pts) {
    const t = this.t, H = this._hist, box = this._refs.hchart; if (!box) return;
    if (!pts || pts.length < 2) { box.replaceChildren(el("div", { class: "empty" }, t.noHistory)); this._refs.hsum.replaceChildren(); this._refs.hhead.textContent = ""; return; }
    const unit = this.st(H.metric)?.attributes?.unit_of_measurement || "";
    const f = (v) => `${v.toLocaleString(this._loc, { maximumFractionDigits: 1 })}${unit ? " " + unit : ""}`;
    const W = 600, HT = 210, pl = 44, pr = 10, pt = 10, pb = 24;
    const xs = pts.map((x) => x[0]), ys = pts.map((x) => x[1]);
    const x0 = xs[0], x1 = xs[xs.length - 1];
    let lo = Math.min(...ys), hi = Math.max(...ys);
    if (hi - lo < 1e-9) { lo -= 1; hi += 1; } else { const pad = (hi - lo) * 0.12; lo -= pad; hi += pad; }
    const X = (x) => pl + ((x - x0) / Math.max(1, x1 - x0)) * (W - pl - pr), Y = (y) => pt + (1 - (y - lo) / (hi - lo)) * (HT - pt - pb);
    const line = pts.map((q, i) => `${i ? "L" : "M"}${X(q[0]).toFixed(1)} ${Y(q[1]).toFixed(1)}`).join("");
    const area = `${line}L${X(x1).toFixed(1)} ${HT - pb}L${X(x0).toFixed(1)} ${HT - pb}Z`;
    const grid = [0, 0.5, 1].map((k) => { const y = pt + k * (HT - pt - pb); const v = hi - k * (hi - lo); return `<line class="gl" x1="${pl}" x2="${W - pr}" y1="${y}" y2="${y}"/><text x="${pl - 6}" y="${y + 3}" text-anchor="end">${Math.round(v * 10) / 10}</text>`; }).join("");
    const fmtT = (ms) => H.range <= 24 ? new Date(ms).toLocaleTimeString(this._loc, { hour: "2-digit", minute: "2-digit" }) : new Date(ms).toLocaleDateString(this._loc, { day: "numeric", month: "short" });
    box.innerHTML = `<svg viewBox="0 0 ${W} ${HT}"><defs><linearGradient id="hg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4cc9f0" stop-opacity=".45"/><stop offset="1" stop-color="#4cc9f0" stop-opacity="0"/></linearGradient></defs>
      ${grid}<path d="${area}" fill="url(#hg)"/><path d="${line}" fill="none" stroke="#4cc9f0" stroke-width="2.4" stroke-linejoin="round" style="filter:drop-shadow(0 0 6px #4cc9f0)"/>
      <text x="${pl}" y="${HT - 6}">${fmtT(x0)}</text><text x="${W - pr}" y="${HT - 6}" text-anchor="end">${fmtT(x1)}</text>
      <line id="hx" class="gl" y1="${pt}" y2="${HT - pb}" x1="-10" x2="-10" stroke="#fff"/><circle id="hc" r="5" cx="-10" cy="-10" fill="#fff" stroke="#4cc9f0" stroke-width="2"/></svg>`;
    const svg = box.querySelector("svg"), hx = svg.querySelector("#hx"), hc = svg.querySelector("#hc");
    const now = pts[pts.length - 1][1];
    this._refs.hhead.textContent = `${t.hNow}: ${f(now)}`;
    svg.addEventListener("pointermove", (e) => {
      const r = svg.getBoundingClientRect(), px = ((e.clientX - r.left) / r.width) * W;
      const tx = x0 + ((px - pl) / (W - pl - pr)) * (x1 - x0);
      let best = pts[0]; for (const q of pts) if (Math.abs(q[0] - tx) < Math.abs(best[0] - tx)) best = q;
      hx.setAttribute("x1", X(best[0])); hx.setAttribute("x2", X(best[0])); hc.setAttribute("cx", X(best[0])); hc.setAttribute("cy", Y(best[1]));
      this._refs.hhead.textContent = `${f(best[1])} · ${new Date(best[0]).toLocaleString(this._loc, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}`;
    });
    svg.addEventListener("pointerleave", () => { hx.setAttribute("x1", -10); hx.setAttribute("x2", -10); hc.setAttribute("cx", -10); this._refs.hhead.textContent = `${t.hNow}: ${f(now)}`; });
    const mk = (l, v) => el("div", { class: "stat" }, el("b", {}, f(v)), el("span", {}, l));
    this._refs.hsum.replaceChildren(mk(t.hMin, Math.min(...ys)), mk(t.hMax, Math.max(...ys)), mk(t.hNow, now));
  }

  /* ---------- simple card ---------- */
  _updateSimple() {
    const r = this._refs; if (!r.sBat) return;
    const t = this.t, img = this._hass.states[this.ents.keys.exterior_image]?.attributes?.entity_picture;
    if (img && r.sImg.getAttribute("src") !== img) r.sImg.src = img;
    r.sImg.style.display = img ? "" : "none";
    const bat = this.num("battery_charge_level"), fuel = this.num("fuel_amount");
    r.sBat.innerHTML = bat != null ? `${Math.round(bat)}<small>%</small>` : fuel != null ? `${fuel.toFixed(0)}<small>L</small>` : "";
    const rng = this.num("distance_to_empty_battery") ?? this.num("distance_to_empty_tank") ?? this.num("electric_range");
    r.sRange.style.display = rng != null ? "" : "none";
    if (rng != null) r.sRange.lastChild.textContent = `${Math.round(rng)} km`;
    const lock = this.val("lock");
    r.sLock.style.display = lock ? "" : "none";
    r.sLock.className = `pill ${lock === "locked" ? "ok" : "warn"}`;
    r.sLock.lastChild.textContent = lock === "locked" ? t.locked : t.unlocked;
    if (this._tiles.lock && this._tiles.unlock) {
      this._tiles.lock.style.display = lock === "locked" ? "none" : "";
      this._tiles.unlock.style.display = lock === "unlocked" ? "none" : "";
    }
  }

  /* ---------- actions ---------- */
  async _press(c) {
    const t = this.t, tile = this._tiles[c.id];
    if (c.confirm && !(await this._confirm(t[c.confirm]))) return;
    const id = this.ents.keys[c.key]; if (!id) return;
    const [dom, svc] = c.svc || ["button", "press"];
    tile.classList.add("busy");
    try {
      await this._hass.callService(dom, svc, { entity_id: id });
      tile.classList.add("ok"); this._toast(`${t[c.label]} · ${t.done}`, "ok");
    } catch (e) { tile.classList.add("err"); this._toast(e.message || t.failed, "err"); }
    tile.classList.remove("busy");
    setTimeout(() => tile.classList.remove("ok", "err"), 2000);
  }

  _confirm(text) {
    const t = this.t, m = this._refs.modal;
    return new Promise((resolve) => {
      const close = (v) => { m.classList.remove("show"); m.replaceChildren(); resolve(v); };
      m.replaceChildren(el("div", { class: "box" }, el("p", {}, text),
        el("div", { class: "row", style: "justify-content:flex-end" },
          el("button", { class: "ghost", onclick: () => close(false) }, t.cancel), el("button", { class: "go", onclick: () => close(true) }, t.ok))));
      m.classList.add("show");
    });
  }

  _toast(text, kind) {
    const x = this._refs.toast; x.textContent = text; x.className = `toast show ${kind || ""}`;
    clearTimeout(this._toastT); this._toastT = setTimeout(() => x.classList.remove("show"), 2800);
  }

  /* ---------- live update ---------- */
  _update() {
    const t = this.t, v = (k) => this.val(k), n = (k) => this.num(k);
    // pills
    const pills = [];
    const lock = v("lock");
    if (lock) pills.push([lock === "locked" ? "ok" : "warn", lock === "locked" ? t.locked : t.unlocked]);
    if (v("charging_active") === "on") pills.push(["info", t.charging]);
    if (v("engine_status") === "on") pills.push(["warn", t.engineOn]);
    if (v("service_due_soon") === "on") pills.push(["warn", t.serviceSoon]);
    const av = this.st("availability"); if (av && !["unavailable", "unknown"].includes(av.state)) pills.push([av.state === "available" ? "ok" : "info", this.fmt("availability")]);
    this._refs.pills?.replaceChildren(...pills.map(([c, txt]) => el("span", { class: `pill ${c}` }, el("i"), txt)));

    // hero
    if (this._refs.g1) {
    const img = this._hass.states[this.ents.keys.exterior_image]?.attributes?.entity_picture;
    if (img && this._refs.img.getAttribute("src") !== img) this._refs.img.src = img;
    this._refs.img.style.display = img ? "" : "none";
    this._refs.carname.textContent = this._hass.devices?.[this._device]?.model || "";
    const bat = n("battery_charge_level"), fuel = n("fuel_amount");
    const g1 = this._refs.g1, g2 = this._refs.g2;
    const pct = bat ?? null;
    g1.big.innerHTML = pct != null ? `${Math.round(pct)}<small>%</small>` : (fuel != null ? `${fuel.toFixed(0)}<small>L</small>` : "—");
    g1.lbl.textContent = bat != null ? this.label("battery_charge_level") : this.label("fuel_amount");
    const tgt = n("target_battery_charge_level");
    const eta = n("estimated_charging_time"), charging = v("charging_status") === "charging";
    if (charging && eta != null && eta > 0) {
      const done = new Date(Date.now() + eta * 60000);
      g1.sub.textContent = `${t.readyAt} ${done.toLocaleTimeString(this._loc, { hour: "2-digit", minute: "2-digit" })}${tgt != null ? ` · ${Math.round(tgt)}%` : ""}`;
    } else g1.sub.textContent = charging && tgt != null ? `${t.chargingTarget} ${Math.round(tgt)}%` : (bat != null ? this.fmt("charging_status") : "");
    const p1 = pct != null ? pct : (fuel != null ? clamp(fuel / 60 * 100, 0, 100) : 0);
    g1.fg.style.strokeDasharray = `${p1 * 0.75} 100`;
    g1.fg.style.stroke = g1.fg.style.color = p1 < 15 ? "var(--bad)" : p1 < 30 ? "var(--warn)" : "#2ee6a6";
    const rng = n("distance_to_empty_battery") ?? n("distance_to_empty_tank") ?? n("electric_range");
    g2.big.innerHTML = rng != null ? `${Math.round(rng)}<small>km</small>` : "—";
    g2.lbl.textContent = this.lang === "sv" ? "Räckvidd" : "Range";
    const odo = n("odometer"); g2.sub.textContent = odo != null ? `${Math.round(odo).toLocaleString(this._loc)} km` : "";
    g2.fg.style.strokeDasharray = `${clamp((rng || 0) / 600 * 100, 0, 100) * 0.75} 100`;

    }
    // strip
    const stat = (key, text) => (this.ents.keys[key] ? el("div", { class: "stat" }, el("b", {}, text ?? this.fmt(key)), el("span", {}, this.label(key))) : null);
    this._refs.strip?.replaceChildren(...[stat("odometer"), stat("trip_meter_manual"), stat("trip_meter_automatic"), stat("average_speed"),
      stat("average_energy_consumption"), stat("average_fuel_consumption"), stat("distance_to_service")].filter(Boolean));

    // tiles state
    if (this._tiles.lock) { this._tiles.lock.classList.toggle("on", lock === "locked"); this._tiles.unlock?.classList.toggle("on", lock === "unlocked"); }

    // kv cards
    for (const [group, rows] of Object.entries(this._rows))
      for (const [key, span] of Object.entries(rows)) {
        if (key === "next_scheduled_action") { const s = this.st(key); span.textContent = s?.state && s.state !== "unknown" ? new Date(s.state).toLocaleString(this._loc) : "—"; }
        else span.textContent = key === "api_requests" ? `${this.fmt(key)} / 10000` : this.fmt(key);
      }

    this._updateCar(); this._updateService(); this._updateTyres(); this._updateWarnings(); this._updateLocation(); this._updateJobs(); this._updateSimple(); this._maybeHistory(); this._hintFns?.forEach((f) => f()); this._updateAll();
  }

  _updateCar() {
    const svg = this._refs.carsvg; if (!svg) return;
    let open = 0;
    svg.querySelectorAll("[data-k]").forEach((node) => {
      const k = node.dataset.k, s = this.val(k), on = s === "on";
      node.classList.toggle("on", on);
      if (on && !k.startsWith("tire_")) open++;
      node.style.opacity = this.ents.keys[k] ? 1 : 0.25;
    });
    const lt = svg.querySelector(".lockicon"); if (lt) lt.textContent = this.val("lock") === "unlocked" ? "🔓" : "🔒";
    const any = [["any_door_open", "mdi:car-door"], ["any_window_open", "mdi:window-open"]];
    const chips = any.filter(([k]) => this.ents.keys[k]).map(([k, ic]) => el("span", { class: `pill ${this.val(k) === "on" ? "warn" : "ok"}` }, el("i"), `${this.label(k)}: ${this.fmt(k)}`));
    this._refs.doorsum.replaceChildren(...chips);
  }

  _updateService() {
    if (!this._refs.svc) return;
    const r = this._refs.svc, t = this.t, s = this.st("service_due_soon");
    const a = s?.attributes || {};
    const days = a.days_left ?? this.num("time_to_service"), km = a.km_left ?? this.num("distance_to_service");
    const wd = a.warn_at_days ?? 30, wk = a.warn_at_km ?? 1500;
    const setBar = (b, value, warn, max, unit) => {
      b.wrap.style.display = value == null ? "none" : "";
      if (value == null) return;
      b.val.textContent = `${Math.round(value).toLocaleString(this._loc)} ${unit}`;
      b.fill.style.width = `${clamp(value / max * 100, 2, 100)}%`;
      b.fill.style.background = b.fill.style.color = value <= warn ? "var(--bad)" : value <= warn * 2 ? "var(--warn)" : "var(--ok)";
    };
    setBar(r.days, days, wd, 365, t.days); setBar(r.km, km, wk, 30000, "km");
    const soon = s?.state === "on";
    r.pill.className = `pill ${s ? (soon ? "warn" : "ok") : "info"}`;
    r.pill.lastChild.textContent = s ? `${soon ? t.serviceSoon : t.serviceFine} · ${t.warnLimit} ${wd} ${t.days} / ${wk} km` : "—";
    r.pill.style.display = s ? "" : "none";
    const rows = ["service_warning", "engine_time_to_service"].filter((k) => this.ents.keys[k]);
    r.kv.replaceChildren(...rows.map((k) => el("div", { class: "r" }, el("span", {}, this.label(k)), el("span", {}, this.fmt(k)))));
  }

  _updateTyres() {
    if (!this._refs.tyres) return;
    const t = this.t, map = { low_pressure: t.low, very_low_pressure: t.veryLow, high_pressure: t.high };
    for (const [key, ref] of Object.entries(this._refs.tyres)) {
      const s = this.st(key), raw = s?.attributes?.raw_state, bad = s?.state === "on";
      ref.c.classList.toggle("bad", bad); ref.c.classList.toggle("ok", s?.state === "off");
      ref.b.textContent = s && !["unavailable", "unknown"].includes(s.state) ? (bad ? (map[raw] || t.problem) : t.normal) : "—";
    }
  }

  _updateWarnings() {
    if (!this._refs.warnHead) return;
    const t = this.t, bad = [];
    for (const k of this._warnKeys) if (this.val(k) === "on") bad.push(k);
    const h = this._refs.warnHead; h.className = `pill ${bad.length ? "bad" : "ok"}`;
    h.lastChild.textContent = bad.length ? `${bad.length} ${t.warnCount}` : t.noWarn;
    this._refs.warnList.replaceChildren(...bad.map((k) => el("span", { class: "pill bad" }, el("i"), this.label(k))));
  }

  _updateLocation() {
    if (!this._refs.mapbox) return;
    const s = this.st("location"); if (!s || !s.attributes.latitude) return;
    const { latitude: la, longitude: lo, heading } = s.attributes;
    const sig = `${la},${lo}`;
    if (sig !== this._mapSig) {
      this._mapSig = sig;
      const d = 0.004, src = `https://www.openstreetmap.org/export/embed.html?bbox=${lo - d * 1.6},${la - d},${lo + d * 1.6},${la + d}&layer=mapnik&marker=${la},${lo}`;
      this._refs.mapbox.replaceChildren(el("iframe", { class: "map", src, loading: "lazy" }));
    }
    const rows = [[this.t.location, `${la.toFixed(5)}, ${lo.toFixed(5)}`], [this.t.reported, s.attributes.reported_by_car ? new Date(s.attributes.reported_by_car).toLocaleString(this._loc) : "—"]];
    const link = el("a", { href: `https://www.google.com/maps?q=${la},${lo}`, target: "_blank", rel: "noopener", style: "color:var(--accent)" }, this.t.openMap);
    this._refs.compass.style.transform = `rotate(${(parseFloat(heading) || 0)}deg)`;
    this._refs.locKv.replaceChildren(...rows.map(([a, b]) => el("div", { class: "r" }, el("span", {}, a), el("span", {}, b))),
      el("div", { class: "r" }, el("span", {}, this.t.heading + (heading != null ? ` ${Math.round(heading)}°` : "")), el("span", { class: "compass" }, this._refs.compass)),
      el("div", { class: "r" }, link, el("span")));
  }

  _jobs() { const s = this.st("next_scheduled_action"); return s?.attributes?.jobs || []; }

  _updateJobs() {
    if (!this._refs.jobs) return;
    const t = this.t, jobs = this._jobs(), sig = JSON.stringify(jobs);
    if (sig === this._jobsSig) return;
    this._jobsSig = sig;
    const names = { "climatization-start": [t.heatOn, "mdi:fire"], "climatization-stop": [t.heatOff, "mdi:snowflake-melt"],
      "engine-start": [t.engOn, "mdi:engine"], "engine-stop": [t.engOff, "mdi:engine-off"], lock: [t.lock, "mdi:car-door-lock"] };
    const rep = { none: "", daily: t.daily, weekdays: t.weekdays, weekends: t.weekends };
    if (!jobs.length) { this._refs.jobs.replaceChildren(el("div", { class: "empty" }, t.none)); return; }
    const hm = (d) => new Date(d).toLocaleTimeString(this._loc, { hour: "2-digit", minute: "2-digit" });
    this._refs.jobs.replaceChildren(...jobs.map((j) => {
      const [name, ic] = names[j.action] || [j.action, "mdi:clock"];
      const group = j.action.startsWith("engine") ? "engine" : "climatization";
      const cd = el("div", { class: "cd", "data-run": j.run_at }, "");
      const meta = el("div", { class: "meta" }, el("b", {}, name));
      if (j.auto) {
        cd.dataset.auto = "1"; cd.dataset.ready = j.ready_at; cd.dataset.group = group;
        meta.append(el("span", {}, `${t.readyAt} ${hm(j.ready_at)} · ${new Date(j.ready_at).toLocaleDateString(this._loc)}${rep[j.repeat] ? " · " + rep[j.repeat] : ""} · auto`),
          el("span", { class: "ainfo", style: "display:block;color:#c9d6ee" }));
      } else {
        meta.append(el("span", {}, `${j.lead > 0 ? `${t.readyAt} ${hm(j.ready_at)} (${j.lead} ${t.minBefore}) · ` : ""}${new Date(j.run_at).toLocaleString(this._loc)}${rep[j.repeat] ? " · " + rep[j.repeat] : ""}`));
      }
      return el("div", { class: "job" }, icon(ic), meta, cd,
        el("button", { class: "ghost", onclick: async () => { try { await this._hass.callService(DOMAIN, "cancel_schedule", { device_id: this._device, job_id: j.id }); } catch (e) { this._toast(e.message, "err"); } } }, t.cancelJob));
    }));
    this._tickCountdown();
  }

  _autoEstimate(group, readyIso) {
    const at = this.st("next_scheduled_action")?.attributes || {}, c = this._outTemp(at.outdoor_entity);
    const m = autoLead(c, at[`lead_table_${group}`]), lim = at[`max_temp_${group}`];
    return { c, m, lim, skip: c != null && lim != null && c > lim, start: new Date(new Date(readyIso).getTime() - m * 60000) };
  }

  _tickCountdown() {
    if (!this._hass || !this._byDev) return;
    const t = this.t;
    this.shadowRoot?.querySelectorAll?.(".cd[data-auto]").forEach((n) => {
      const e = this._autoEstimate(n.dataset.group, n.dataset.ready), info = n.parentElement.querySelector(".ainfo");
      n.dataset.run = e.start.toISOString();
      n.style.opacity = e.skip ? 0.35 : 1;
      const temp = e.c == null ? `${t.noTemp}` : `${t.outdoor} ${e.c.toFixed(0)} °C`;
      if (info) info.textContent = e.skip ? `${temp} > ${e.lim} °C → ${t.wontStart}`
        : `${t.startsAt} ${e.start.toLocaleTimeString(this._loc, { hour: "2-digit", minute: "2-digit" })} (${temp} → ${e.m} ${t.minutes})`;
    });
    this.shadowRoot?.querySelectorAll?.(".cd[data-run]").forEach((n) => {
      let s = Math.round((new Date(n.dataset.run) - Date.now()) / 1000);
      if (s < 0) s = 0;
      const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60, p = (z) => String(z).padStart(2, "0");
      n.textContent = h ? `${h}:${p(m)}:${p(x)}` : `${p(m)}:${p(x)}`;
    });
  }

  _updateAll() {
    const tb = this._refs.all; if (!tb) return;
    const open = tb.closest("details")?.open; if (!open) return;
    const rows = this.ents.all.map((id) => this._hass.states[id]).filter(Boolean)
      .sort((a, b) => (a.attributes.friendly_name || a.entity_id).localeCompare(b.attributes.friendly_name || b.entity_id));
    tb.replaceChildren(...rows.map((s) => {
      const ts = s.attributes.reported_by_car;
      const val = this._hass.formatEntityState ? (() => { try { return this._hass.formatEntityState(s); } catch (e) { return s.state; } })() : s.state;
      return el("tr", { "data-q": `${s.attributes.friendly_name} ${s.entity_id}`.toLowerCase() },
        el("td", {}, s.attributes.friendly_name || s.entity_id, el("small", {}, s.entity_id + (ts ? ` · ${new Date(ts).toLocaleString(this._loc)}` : ""))), el("td", {}, val));
    }));
    this._filterAll();
  }
  _filterAll() {
    const q = (this._refs.search?.value || "").toLowerCase();
    this._refs.all?.querySelectorAll("tr").forEach((r) => { r.style.display = !q || r.dataset.q.includes(q) ? "" : "none"; });
  }
}

class VolvoPlusPanel extends VolvoPlusBase {}

class VolvoPlusCard extends VolvoPlusBase {
  get _cardMode() { return true; }
  setConfig(cfg) {
    this._cfg = cfg || {}; this._device = null; this._built = false;
    if (this._hass) this.hass = this._hass;
  }
  getCardSize() {
    const sizes = { hero: 5, strip: 2, controls: 3, schedule: 5, heater: 3, car_start: 3, jobs: 2, status: 7, battery: 5, range: 3, driving: 4,
      service: 4, tyres: 3, warnings: 2, location: 5, connection: 3, alldata: 2, pills: 1, history: 6, simple: 6 };
    return this._wanted().reduce((a, k) => a + (sizes[k] || 3), 0);
  }
}

const CARD_TYPES = {
  hero: ["Instrument", ["hero", "strip"]], controls: ["Controls", ["controls"]], scheduler: ["Scheduler (heater + start)", ["schedule", "jobs"]],
  heater: ["Heater timer", ["heater"]], "car-start": ["Car start timer", ["car_start"]], jobs: ["Active automations", ["jobs"]],
  status: ["Vehicle status", ["status"]], battery: ["Battery & charging", ["battery"]], range: ["Range & fuel", ["range"]],
  driving: ["Driving & statistics", ["driving"]], service: ["Service", ["service"]], tyres: ["Tyres", ["tyres"]],
  warnings: ["Warnings", ["warnings"]], location: ["Location", ["location"]], connection: ["Connection", ["connection"]],
  history: ["History charts", ["history"]], simple: ["Simple (tablet / TV)", ["simple"]],
  "all-data": ["All data", ["alldata"]],
};

if (!customElements.get("volvo-plus-panel")) customElements.define("volvo-plus-panel", VolvoPlusPanel);
if (!customElements.get("volvo-plus-card")) customElements.define("volvo-plus-card", VolvoPlusCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "volvo-plus-card", name: "Volvo Plus", description: "Any Volvo Plus section: sections: [hero, controls, ...]" });
for (const [k, [name, secs]] of Object.entries(CARD_TYPES)) {
  const tag = `volvo-plus-${k}-card`;
  if (!customElements.get(tag)) {
    customElements.define(tag, class extends VolvoPlusCard { setConfig(c) { super.setConfig({ sections: secs, ...c }); } });
    window.customCards.push({ type: tag, name: `Volvo Plus – ${name}`, description: "Volvo Plus dashboard card" });
  }
}
