import React, { useState, useRef, useMemo, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Recycle,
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
  Result,
} from "./solver";
import "./style.css";

const fmt = (x: number) =>
  x.toLocaleString("fr-FR", { maximumFractionDigits: 2 });
function clock(t: number) {
  return Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
}
const methods = ["Clarke-Wright", "Clarke-Wright + Tabou"];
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
type SaveItem = { date: string; s: Scenario; method: number };
function App() {
  const [s, scenario] = useState(initial),
    [method, choose] = useState(0),
    [options, result] = useState<Result[]>([]);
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
  const [history, save] = useState<SaveItem[]>(() => {
    try {
      return JSON.parse(localStorage.getItem("sw.python") || "[]");
    } catch {
      return [];
    }
  });
  const revision = useRef(0);
  const res = options[method];
  const legs = useMemo(() => (res ? timeline(s, res) : []), [s, res]);
  const duration = Math.max(0, ...legs.map((r) => r.at(-1)!.end));
  const time = progress * duration;
  const bins = selected(s),
    bin = s.bins.find((b) => b.id === id);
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
  async function solve(auto = true, input = s, both = method === 1) {
    const token = ++revision.current;
    wait(true);
    warn("");
    run(false);
    adding(false);
    try {
      const data = both
        ? await request("compare", { ...input, method: "tabou" })
        : [await request("solve", { ...input, method: "cw" })];
      if (token !== revision.current) return;
      result(data);
      hide([]);
      seek(auto ? 0 : 0.31);
      run(auto && selected(input).length > 0);
      if (auto) drawer(false);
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
        choose(0);
        await solve(false, next, true);
      }
    } catch (e) {
      if (token === revision.current) warn((e as Error).message);
    } finally {
      if (token === revision.current) wait(false);
    }
  }
  useEffect(() => {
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
              method: methods[method],
              result: res,
              comparison: options,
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
  const action = (name: string) => {
    run(false);
    open(name);
    if (
      name === "Comparaison" &&
      options.length < 2 &&
      !busy &&
      s.bins.length &&
      s.capacity
    )
      solve(false, s, true);
  };
  return (
    <div className="shell">
      <header>
        <strong>
          <Recycle size={35} strokeWidth={2.7} />
          Smart Waste
        </strong>
        <nav>
          {["Simulation", "Comparaison", "Historique"].map((n, i) => (
            <button
              key={n}
              aria-label={n}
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
          Marrakech <b>AI</b>
        </span>
      </header>
      <main>
        <aside className={mobile ? "visible" : ""}>
          <h2>
            <SlidersHorizontal />
            Scénario de collecte
            <button className="mobile" onClick={() => drawer(false)}>
              <X />
            </button>
          </h2>
          <label>
            Méthode <b>Python</b>
          </label>
          <select
            disabled={busy}
            value={method}
            onChange={(e) => {
              choose(+e.target.value);
              run(false);
              seek(0);
            }}
          >
            {methods.map((m, i) => (
              <option key={m} value={i}>
                {m}
              </option>
            ))}
          </select>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label>Poubelles</label>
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
          <label>
            Seuil de remplissage <b>{s.threshold} %</b>
          </label>
          <input
            type="range"
            min="0"
            max="100"
            value={s.threshold}
            onChange={(e) => edit({ threshold: +e.target.value })}
          />
          <label>Capacité par bac</label>
          <div className="unit">
            <input
              type="number"
              value={s.capacity || ""}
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
          <button className="link" onClick={() => expand(!more)}>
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
              <button
                className="link"
                onClick={() => {
                  regenerate(55, 42, true);
                  choose(0);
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
          {error && <p role="alert">{error}</p>}
          <hr />
          <h2>
            Flotte{" "}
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
              </div>
              {hidden.includes(k) ? <EyeOff /> : <Eye />}
            </button>
          ))}
          <button className="link" onClick={exportJson}>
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
          <div className="stats">
            <div>
              <Route />
              <span>
                Distance totale<b>{res ? fmt(res.distance) + " km" : "—"}</b>
              </span>
            </div>
            <div>
              <Trash2 />
              <span>
                Bacs à collecter
                <b>
                  {bins.length} / {s.bins.length}
                </b>
              </span>
            </div>
            <div title="20 km/h et 30 secondes par collecte">
              <Clock3 />
              <span>
                Durée estimée
                <b>{res ? Math.ceil(duration / 60) + " min" : "—"}</b>
              </span>
            </div>
          </div>
          <button
            className="add"
            disabled={s.bins.length >= 300}
            onClick={() => {
              adding(!add);
              run(false);
            }}
          >
            {add ? <X /> : <Plus />}
            {add ? "Cliquez sur la carte" : "Ajouter un bac"}
          </button>
          <button className="mobile config" onClick={() => drawer(true)}>
            <SlidersHorizontal />
            Scénario
          </button>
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
              {busy ? "Calcul Python…" : error || "Recalculer les tournées"}
            </button>
          )}
        </article>
      </main>
      {panel && (
        <div className="shade" onClick={() => open("")}>
          <div
            className="dialog"
            role="dialog"
            onClick={(e) => e.stopPropagation()}
          >
            <h2>
              {panel === "Bac" ? "Bac " + id : panel}
              <button onClick={() => open("")}>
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
                        choose(item.method);
                        open("");
                        drawer(false);
                      }}
                    >
                      {item.date}
                      <br />
                      {item.s.bins.length} bacs · {methods[item.method]}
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
            {panel === "Comparaison" &&
              (busy ? (
                <p>Calcul Python en cours…</p>
              ) : options.length === 2 ? (
                <>
                  <p>
                    {bins.length} bacs sélectionnés · Python · Distances à vol
                    d’oiseau
                  </p>
                  {options.map((r, i) => (
                    <button
                      key={i}
                      className="compare"
                      onClick={() => {
                        choose(i);
                        seek(0);
                        open("");
                      }}
                    >
                      <b>{methods[i]}</b>
                      <span>
                        {r.distance.toFixed(4).replace(".", ",")} km ·{" "}
                        {fmt(r.seconds * 1000)} ms
                      </span>
                      <div
                        style={{
                          width:
                            (100 * r.distance) / (options[0].distance || 1) +
                            "%",
                          background: colors[i],
                        }}
                      />
                    </button>
                  ))}
                  <p>
                    Temps cumulé, initialisation comprise. Clique sur une
                    méthode pour afficher sa tournée.
                  </p>
                  <p>
                    Gain de Tabou sur les tournées initiales :{" "}
                    {options[0].distance
                      ? Math.max(
                          0,
                          100 * (1 - options[1].distance / options[0].distance),
                        ).toLocaleString("fr-FR", {
                          maximumFractionDigits: 4,
                        }) + " %"
                      : "—"}
                  </p>
                  <button className="secondary" onClick={exportJson}>
                    <Download />
                    Exporter les résultats
                  </button>
                </>
              ) : (
                <p>
                  {error ||
                    "Calcule les tournées pour comparer les deux méthodes."}
                </p>
              ))}
          </div>
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
