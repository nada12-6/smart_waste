import React, { useState, useRef, useMemo, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Recycle,
  PackageOpen,
  Truck,
  MapPin,
  Map as MapIcon,
  ChartColumn,
  History,
  SlidersHorizontal,
  Play,
  Pause,
  RotateCcw,
  Trash2,
  Route,
  Clock3,
  Plus,
  Minus,
  RefreshCw,
  Settings2,
  Eye,
  EyeOff,
  X,
  Download,
  Shuffle,
  Check,
  Save,
} from "lucide-react";
import MapView, { colors, truck } from "./Map";
import {
  initial,
  timeline,
  selected,
  demand,
  Point,
  Scenario,
  Outcome, Algorithm, methodId,
} from "./solver";
import "./style.css";
import Comparison from "./Comparison";

const fmt = (x: number) =>
  x.toLocaleString("fr-FR", { maximumFractionDigits: 2 });
function clock(t: number) {
  return Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
}
const defaultComparison = "tabou";
function Step({
  v,
  set,
  min,
  max,
}: {
  v: number;
  set: (n: number) => void;
  min: number;
  max: number;
}) {
  return (
    <div className="step">
      <button
        aria-label="Diminuer"
        disabled={v <= min}
        onClick={() => set(v - 1)}
      >
        <Minus />
      </button>
      <input
        key={v}
        type="number"
        defaultValue={v}
        min={min}
        max={max}
        onKeyDown={(e) => {
          if (e.key === "Enter") e.currentTarget.blur();
        }}
        onBlur={(e) => {
          const n = Math.min(max, Math.max(min, Math.round(+e.target.value)));
          e.target.value = String(n);
          if (n !== v) set(n);
        }}
      />
      <button
        aria-label="Augmenter"
        disabled={v >= max}
        onClick={() => set(v + 1)}
      >
        <Plus />
      </button>
    </div>
  );
}
type SaveItem = { date: string; s: Scenario; method: number | string };
function App() {
  const [s, scenario] = useState(initial),
    [method, choose] = useState("cw"),
    [options, result] = useState<Outcome[]>([]),
    [methods, setMethods] = useState<Algorithm[]>([]);
  const label = (id: string) => methods.find(m => m.id === id)?.name ?? (id === "cw" ? "Clarke-Wright" : id);
  const algorithm = methods.find(m => m.id === method);
  const [running, run] = useState(false),
    [speed, rate] = useState(1),
    [progress, seek] = useState(0.31);
  const [error, warn] = useState(""),
    [busy, wait] = useState(false),
    [hidden, hide] = useState<number[]>([]),
    [add, adding] = useState(false);
  const [panel, open] = useState(""),
    [id, select] = useState(0),
    [more, expand] = useState(false),
    [mobile, drawer] = useState(false);
  const [fleetTab, setFleetTab] = useState(false);
  const [history, save] = useState<SaveItem[]>(() => {
    try {
      return JSON.parse(localStorage.getItem("sw.python") || "[]");
    } catch {
      return [];
    }
  });
  const revision = useRef(0);
  const outcome = options.find((r) => r.method === method);
  const res = outcome && "routes" in outcome ? outcome : undefined;
  const message = outcome && "message" in outcome ? outcome.message : error;
  const [comparison, setComparison] = useState<Record<string, Outcome>>({});
  const batch = useRef(0);
  const [started, startComparison] = useState(false);
  const rows = methods.map(m => comparison[m.id]).filter(Boolean);
  const legs = useMemo(() => (res ? timeline(s, res) : []), [s, res]);
  const duration = Math.max(0, ...legs.map((r) => r.at(-1)!.end));
  const time = progress * duration;
  const bins = selected(s),
    bin = s.bins.find((b) => b.id === id);
  const volume = bins.reduce((sum, b) => sum + demand(s, b), 0);
  const capacity = s.caps.reduce((sum, c) => sum + c, 0);
  const loads = legs.map((r) =>
    r.reduce(
      (v, l) =>
        v +
        (l.id && l.arrival <= time
          ? demand(
              s,
              s.bins.find((b) => b.id === l.id)!,
            )
          : 0),
      0,
    ),
  );
  useEffect(() => {
    if (!running) return;
    const t = performance.now(),
      start = progress;
    const timer = setInterval(() => {
      const p = Math.min(
        1,
        start + ((performance.now() - t) * speed * 30) / (duration * 1000),
      );
      seek(p);
      if (p >= 1) run(false);
    }, 40);
    return () => clearInterval(timer);
  }, [running, speed, duration]);
  function edit(p: Partial<Scenario>) {
    revision.current++;
    batch.current++;
    startComparison(false);
    setComparison({});
    scenario({ ...s, ...p });
    result([]);
    run(false);
    seek(0);
    hide([]);
    warn("");
    wait(false);
    adding(false);
  }
  function move(i: number, p: Point) {
    const xy = { lat: p.lat, lng: p.lng };
    if (i === 0) edit({ depot: xy });
    else if (i === -1 && s.bins.length < 300)
      edit({
        bins: [
          ...s.bins,
          { ...xy, id: Math.max(0, ...s.bins.map((b) => b.id)) + 1, fill: 90 },
        ],
      });
    else edit({ bins: s.bins.map((b) => (b.id === i ? { ...b, ...xy } : b)) });
  }

  async function request(path: string, body: unknown) {
    const r = await fetch("/api/" + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).catch(() => null);
    if (!r || !r.headers.get("content-type")?.includes("application/json"))
      throw Error(
        "API Python indisponible. Lancez le serveur avec lancer.cmd et ouvrez http://127.0.0.1:8000.",
      );
    const json = await r.json();
    if (!r.ok)
      throw Error(
        typeof json.detail === "string"
          ? json.detail
          : "Vérifiez les données du scénario.",
      );
    return json;
  }
  async function solve(auto = true, input = s, selectedMethod = method) {
    const token = ++revision.current;
    wait(true);
    warn("");
    run(false);
    adding(false);
    try {
      const data: Outcome[] = selectedMethod !== "cw"
        ? await request("compare", { ...input, method: selectedMethod })
        : [await request("solve", { ...input, method: "cw" })];
      if (token !== revision.current) return;
      result(data);
      hide([]);
      seek(auto ? 0 : 0.31);
      const solved = data.some(r => r.method === selectedMethod && "routes" in r);
      run(auto && solved && selected(input).length > 0);
      if (auto && solved) drawer(false);
      if (!selected(input).length) warn("Aucun bac au niveau du seuil.");
    } catch (e) {
      if (token === revision.current) {
        result([]);
        warn((e as Error).message);
      }
    } finally {
      if (token === revision.current) wait(false);
    }
  }
  async function regenerate(n: number, seed: number, reset = false) {
    const token = ++revision.current;
    wait(true);
    run(false);
    warn("");
    const current = reset ? initial : s;
    try {
      const data = await request("instances/generate", {
        n,
        seed,
        capacity: current.capacity,
        threshold: current.threshold,
      });
      if (token !== revision.current) return;
      const next = { ...current, bins: data.bins, seed };
      edit(next);
      if (reset) {
        choose("cw");
        await solve(false, next, defaultComparison);
      }
    } catch (e) {
      if (token === revision.current) warn((e as Error).message);
    } finally {
      if (token === revision.current) wait(false);
    }
  }
  useEffect(() => {
    fetch("/api/algorithms")
      .then(r => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(setMethods)
      .catch(() => warn("Impossible de charger les méthodes. Vérifiez le serveur Python."));
    regenerate(55, 42, true);
  }, []);
  function remember(items: SaveItem[]) {
    save(items);
    try {
      localStorage.setItem("sw.python", JSON.stringify(items));
    } catch {
      warn("Stockage local indisponible.");
    }
  }
  function exportJson() {
    const url = URL.createObjectURL(
      new Blob(
        [
          JSON.stringify(
            {
              scenario: s,
              method: label(method),
              result: res,
              comparison: started && rows.length === methods.length ? rows : options,
            },
            null,
            2,
          ),
        ],
        { type: "application/json" },
      ),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "smart-waste.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function compareAll() {
    const current = ++batch.current;
    setComparison({});
    startComparison(true);
    // Chaque requête utilise le même instantané. Un échec reste propre au solveur.
    for (const { id } of methods) {
      request("solve", { ...s, method: id })
        .catch((err: Error) => ({ method: id, status: "error", message: err.message }))
        .then((value: Outcome) => {
          if (batch.current === current) {
            setComparison(previous => ({ ...previous, [id]: value }));
          }
        });
    }
  }
  const action = (name: string) => {
    drawer(false);
    run(false);
    open(name);
    if (name === "Comparaison" && !started && methods.length && s.capacity && s.bins.length)
      compareAll();
  };
  return (
    <div className="shell" onKeyDown={(e) => {
      if (e.key === "Escape") { open(""); drawer(false); adding(false); }
    }}>
      <header>
        <strong>
          <Recycle size={35} strokeWidth={2.7} />
          <span>Smart<span className="brand-accent">Waste</span></span>
        </strong>
        <nav aria-label="Navigation principale">
          {["Simulation", "Comparaison", "Historique"].map((n, i) => (
            <button
              key={n}
              aria-label={n}
              disabled={n === "Comparaison" && (busy || !methods.length)}
              title={n}
              className={(panel || "Simulation") === n ? "active" : ""}
              onClick={() => action(i ? n : "")}
            >
              {i === 0 ? <MapIcon /> : i === 1 ? <ChartColumn /> : <History />}
              {n}
            </button>
          ))}
        </nav>
        <span className="city">
          <MapPin />
          Marrakech
        </span>
      </header>
      <main>
        <div className="stats" aria-label="Indicateurs de collecte">
          <div><Trash2 /><span>Bacs à collecter<b>{bins.length} / {s.bins.length}</b></span></div>
          <div title={fmt(capacity) + " L disponibles dans la flotte"}>
            <PackageOpen /><span>Volume à collecter<b className={volume > capacity ? "over" : ""}>{fmt(volume)} L</b></span>
          </div>
          <div><Route /><span>Distance totale<b>{res ? fmt(res.distance) + " km" : "—"}</b></span></div>
          <div title="Simulation à 20 km/h et 30 secondes par collecte">
            <Clock3 /><span>Durée estimée<b>{res ? Math.ceil(duration / 60) + " min" : "—"}</b></span>
          </div>
        </div>
        <div className="map-head">
          <div className="map-title"><h1>Tournées de collecte</h1><span>{label(method)}</span></div>
          <button
            className="add"
            aria-pressed={add}
            disabled={busy || s.bins.length >= 300}
            onClick={() => {
              adding(!add);
              run(false);
            }}
          >
            {add ? <X /> : <Plus />}
            {add ? "Cliquez sur la carte" : "Ajouter un bac"}
          </button>
          <button className="mobile config" onClick={() => { setFleetTab(false); drawer(true); }}>
            <SlidersHorizontal />
            Scénario
          </button>
        </div>
        {mobile && <button className="mobile backdrop" aria-label="Fermer le panneau" onClick={() => drawer(false)} />}
        <aside className={mobile ? "visible" : ""}>
          <div className="settings-tabs">
            <button aria-pressed={!fleetTab} onClick={() => setFleetTab(false)}><SlidersHorizontal />Scénario</button>
            <button aria-pressed={fleetTab} onClick={() => setFleetTab(true)}><Truck />Flotte</button>
            <button className="mobile" aria-label="Fermer" onClick={() => drawer(false)}><X /></button>
          </div>
          <div hidden={fleetTab}>
            <label htmlFor="method">Méthode de calcul</label>
            <select id="method"
              disabled={busy}
              value={method}
              onChange={(e) => {
                const next = e.target.value;
                choose(next);
                hide([]);
                if (s.bins.length && s.capacity && !options.some(r => r.method === next && "routes" in r))
                  solve(false, s, next);
                run(false);
                seek(0);
              }}
            >
              {methods.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>
            {algorithm?.maxBins && (
              <p role="status" className="text-sm mt-2">
                {res?.optimal ? "Optimum prouvé · " : ""}
                {bins.length} bacs retenus sur {algorithm.maxBins} autorisés · {algorithm.seconds} s max.
                {bins.length > algorithm.maxBins && " Augmente le seuil ou réduis le nombre de bacs."}
              </p>
            )}
            <label>Taille du scénario</label>
            <div className="presets">
              {[15, 30, 55].map(n => (
                <button key={n} disabled={busy || !s.capacity}
                  aria-pressed={s.bins.length === n}
                  onClick={() => { if (s.bins.length !== n) regenerate(n, s.seed); }}>
                  {n} bacs
                </button>
              ))}
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label>Bacs</label>
                <Step
                  v={s.bins.length}
                  min={1}
                  max={300}
                  set={(n) => regenerate(n, s.seed)}
                />
              </div>
              <div>
                <label>Camions</label>
                <Step
                  v={s.caps.length}
                  min={1}
                  max={10}
                  set={(n) =>
                    edit({
                      caps: Array.from({ length: n }, (_, i) => s.caps[i] ?? 900),
                    })
                  }
                />
              </div>
            </div>
            <label htmlFor="threshold">
              Seuil de remplissage <b>{s.threshold} %</b>
            </label>
            <input
              id="threshold"
              type="range"
              min="0"
              max="100"
              value={s.threshold}
              onChange={(e) => edit({ threshold: +e.target.value })}
            />
            <label htmlFor="capacity">Capacité par bac</label>
            <div className="unit">
              <input
                type="number"
                id="capacity" value={s.capacity || ""}
                onChange={(e) =>
                  edit({
                    capacity: Math.max(
                      0,
                      Math.min(10000, Math.round(+e.target.value)),
                    ),
                  })
                }
              />
              L
            </div>
            <div className="capacity-summary">
              <span>Capacité de la flotte</span><b>{fmt(capacity)} L</b>
            </div>
            {volume > capacity && <p role="alert">Il manque {fmt(volume - capacity)} L de capacité. Modifie la flotte ou le seuil.</p>}
            <button className="link" aria-expanded={more} onClick={() => expand(!more)}>
              <Settings2 />
              Paramètres avancés<span>{more ? "−" : "+"}</span>
            </button>
            {more && (
              <section>
                <label>Graine aléatoire</label>
                <Step
                  v={s.seed}
                  min={0}
                  max={9999999}
                  set={(seed) => regenerate(s.bins.length, seed)}
                />
                <button
                  className="link"
                  onClick={() => {
                    regenerate(55, 42, true);
                    choose("cw");
                    expand(false);
                  }}
                >
                  <RotateCcw />
                  Rétablir l’exemple
                </button>
              </section>
            )}
            <button
              className="primary"
              onClick={() => solve()}
              disabled={busy || !s.capacity || !s.bins.length}
            >
              <RefreshCw />
              {busy
                ? "Calcul…"
                : res
                  ? "Relancer la simulation"
                  : "Calculer les tournées"}
            </button>
            <div className="flex gap-2 mt-2">
              <button
                className="secondary"
                onClick={() => regenerate(s.bins.length || 55, s.seed + 1)}
              >
                <Shuffle />
                Générer
              </button>
              <button
                className="secondary"
                onClick={() => {
                  remember(
                    [
                      { date: new Date().toLocaleString("fr-FR"), s, method },
                      ...history,
                    ].slice(0, 30),
                  );
                  action("Historique");
                }}
              >
                <Save />
                Enregistrer
              </button>
            </div>
            {message && <p role="alert">{message}</p>}
          </div>
          <div hidden={!fleetTab}>
            <h2>
              Camions{" "}
              <small>
                {res
                  ? res.routes.filter((r) => r.length).length +
                    " / " +
                    s.caps.length +
                    " actifs"
                  : "En attente"}
              </small>
            </h2>
            {s.caps.map((c, k) => (
              <button
                key={k}
                className="fleet"
                style={{ opacity: hidden.includes(k) ? 0.45 : 1 }}
                onClick={() =>
                  hide(
                    hidden.includes(k)
                      ? hidden.filter((i) => i !== k)
                      : [...hidden, k],
                  )
                }
                aria-pressed={!hidden.includes(k)}
                disabled={!res?.routes[k]?.length}
                title="Afficher ou masquer le trajet"
              >
                <span dangerouslySetInnerHTML={{ __html: truck(colors[k]) }} />
                <div>
                  <div className="row">
                    <b>Camion {k + 1}</b>
                    {fmt(loads[k] || 0)} / {c} L
                  </div>
                  <div className="track">
                    <div
                      style={{
                        width: (100 * (loads[k] || 0)) / c + "%",
                        background: colors[k],
                      }}
                    />
                  </div>
                  {res && <span className="stops">{res.routes[k].length
                    ? "Dépôt → " + res.routes[k].join(" → ") + " → Dépôt"
                    : "Aucune tournée"}</span>}
                </div>
                {hidden.includes(k) ? <EyeOff /> : <Eye />}
              </button>
            ))}
            <hr />
            <h2>Capacités par camion</h2>
            <section>
                {s.caps.map((c, k) => (
                  <div className="row" key={k}>
                    Camion {k + 1} (L)
                    <Step
                      min={1}
                      max={100000}
                      v={c}
                      set={(n) =>
                        edit({ caps: s.caps.map((x, i) => (i === k ? n : x)) })
                      }
                    />
                  </div>
                ))}
            </section>
            <button className="secondary" onClick={() => setFleetTab(false)}>Retour au scénario</button>
          </div>
          <button className="link export" onClick={exportJson}>
            <Download />
            Exporter en JSON
          </button>
        </aside>
        <article>
          <MapView
            s={s}
            legs={legs}
            time={time}
            move={move}
            hidden={hidden}
            add={add}
            select={(i) => {
              select(i);
              action("Bac");
            }}
          />
          {res && duration > 0 ? (
            <div className="player">
              <button
                className="play"
                title={running ? "Pause" : "Lecture"}
                onClick={() => {
                  if (progress >= 1) seek(0);
                  run(!running);
                }}
              >
                {running ? <Pause fill="white" /> : <Play fill="white" />}
              </button>
              <button
                title="Revenir au début"
                onClick={() => {
                  run(false);
                  seek(0);
                }}
              >
                <RotateCcw />
              </button>
              {clock(time)}
              <input
                type="range"
                aria-label="Temps simulé"
                min="0"
                max="1000"
                value={progress * 1000}
                onChange={(e) => {
                  run(false);
                  seek(+e.target.value / 1000);
                }}
              />
              {clock(duration)}
              <select
                title="Vitesse"
                value={speed}
                onChange={(e) => rate(+e.target.value)}
              >
                {[1, 2, 5, 10].map((v) => (
                  <option key={v} value={v}>
                    ×{v}
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <button
              className="primary recalc"
              disabled={!s.capacity || busy || !s.bins.length}
              onClick={() => solve()}
            >
              {busy ? "Calcul Python…" : message || "Recalculer les tournées"}
            </button>
          )}
        </article>
      </main>
      {panel && (
        <div className="shade" onClick={() => open("")}>
          <div
            className={panel === "Comparaison" ? "dialog comparison-dialog" : "dialog"}
            aria-label={panel}
            role="dialog"
            onClick={(e) => e.stopPropagation()}
          >
            <h2>
              {panel === "Bac" ? "Bac " + id : panel}
              <button aria-label="Fermer" onClick={() => open("")}>
                <X />
              </button>
            </h2>
            {panel === "Bac" && bin && (
              <>
                <label>
                  Remplissage <b>{bin.fill} %</b>
                </label>
                <input
                  type="range"
                  value={bin.fill}
                  onChange={(e) =>
                    edit({
                      bins: s.bins.map((b) =>
                        b.id === id ? { ...b, fill: +e.target.value } : b,
                      ),
                    })
                  }
                />
                <p>
                  {fmt(demand(s, bin))} L ·{" "}
                  {bin.fill >= s.threshold ? "À collecter" : "Sous le seuil"}
                </p>
                <div className="flex gap-2">
                  <button
                    className="secondary"
                    disabled={s.bins.length <= 1}
                    onClick={() => {
                      edit({ bins: s.bins.filter((b) => b.id !== id) });
                      open("");
                    }}
                  >
                    <Trash2 />
                    Supprimer
                  </button>
                  <button className="primary" onClick={() => open("")}>
                    <Check />
                    Terminé
                  </button>
                </div>
              </>
            )}
            {panel === "Historique" &&
              (!history.length ? (
                <p>
                  Enregistre un scénario pour le retrouver ici sur cet appareil.
                </p>
              ) : (
                history.map((item, i) => (
                  <div className="entry" key={i}>
                    <button
                      onClick={() => {
                        edit(item.s);
                        choose(methodId(item.method));
                        open("");
                        drawer(false);
                      }}
                    >
                      {item.date}
                      <br />
                      {item.s.bins.length} bacs · {label(methodId(item.method))}
                    </button>
                    <button
                      onClick={() =>
                        remember(history.filter((_, j) => j !== i))
                      }
                    >
                      <Trash2 />
                    </button>
                  </div>
                ))
              ))}
            {panel === "Comparaison" && (
              !s.capacity || !s.bins.length ? (
                <p>Ajoute des bacs et indique une capacité positive pour lancer la comparaison.</p>
              ) : (
                <Comparison methods={methods} results={comparison} scenario={s}
                  retry={compareAll} download={exportJson}
                  display={id => {
                    result(rows);
                    choose(id);
                    hide([]);
                    seek(0);
                    warn("");
                    open("");
                  }}
                />
              )
            )}
          </div>
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
