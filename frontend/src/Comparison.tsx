import { ArrowUpRight, Download, RefreshCw, CheckCircle2 } from "lucide-react";
import { Algorithm, Outcome, Result, Scenario, selected } from "./solver";
import "./comparison.css";

type Props = {
  methods: Algorithm[];
  results: Record<string, Outcome>;
  scenario: Scenario;
  display: (id: string) => void;
  retry: () => void;
  download: () => void;
};

const number = (x: number, digits = 2) =>
  x.toLocaleString("fr-FR", { maximumFractionDigits: digits });
const duration = (seconds: number) =>
  seconds > 0 && seconds < 0.00001 ? "< 0,01 ms" : number(seconds * 1000) + " ms";

function Bar({ value, max, text, title }: {
  value: number; max: number; text: string; title: string;
}) {
  return (
    <div className="metric-bar">
      <div><span>{title}</span><b>{text}</b></div>
      <div className="metric-track" aria-hidden="true">
        <div style={{ width: (max ? 100 * value / max : 0) + "%" }} />
      </div>
    </div>
  );
}

export default function Comparison({methods, results, scenario, display, retry, download}: Props) {
  const completed = Object.values(results);
  const ready = completed.filter((r): r is Result => "routes" in r);
  const pending = methods.length - completed.length;
  const count = selected(scenario).length;
  const longest = Math.max(0, ...ready.map(r => r.distance));
  const slowest = Math.max(0, ...ready.map(r => r.seconds));
  const shortest = Math.min(...ready.map(r => r.distance));
  const proven = ready.some(r => r.optimal && Math.abs(r.distance - shortest) < 1e-7);
  const base = ready.find(r => r.method === "cw")?.distance;
  const gain = (d: number) => base && base > 0 ? 100 * (base - d) / base : null;
  const saving = ready.length ? gain(shortest) : null;
  const smallestLimit = Math.min(...methods.map(m => m.maxBins ?? Infinity));
  const overLimit = methods.some(m => m.maxBins != null && count > m.maxBins);
  const errors = completed.filter(r => "message" in r);
  const commonError = errors.length === methods.length && errors.every(r => r.message === errors[0].message);

  return (
    <div className="benchmark">
      <div className="bench-context">
        {count} bacs retenus sur {scenario.bins.length} · {scenario.caps.length} camion{scenario.caps.length > 1 ? "s" : ""} · Seuil de {scenario.threshold} %
      </div>
      <div className="bench-strip" aria-live="polite">
        <div>{proven ? "Optimum prouvé" : "Meilleure distance"}
          <b>{ready.length ? number(shortest, 4) + " km" : "—"}</b>
        </div>
        <div>Gain sur Clarke-Wright<b>{saving == null ? "—" : number(saving) + " %"}</b></div>
        <div>{pending ? "Calculs terminés" : "Solutions validées"}
          <b>{pending ? completed.length : ready.length} / {methods.length}</b>
        </div>
      </div>
      <div className="bench-head" aria-hidden="true">
        <span>Méthode</span><span>Distance parcourue</span><span>Temps de calcul</span><span>Gain</span>
      </div>
      {methods.map(m => {
        const r = results[m.id];
        if (!r || "message" in r) return (
          <div className="bench-row unavailable" key={m.id}>
            <b>{m.name}</b>
            <div>{!r ? "Calcul en cours…" : commonError ? "Calcul impossible" :
              m.maxBins && count > m.maxBins ? "Limite de " + m.maxBins + " bacs sélectionnés" :
              (r.status === "limit" ? "Calcul interrompu · " : "") + r.message}</div>
          </div>
        );
        const trucks = r.routes.filter(t => t.length).length;
        const best = Math.abs(r.distance - shortest) < 1e-7;
        const delta = gain(r.distance);
        return (
          <button type="button" key={m.id} onClick={() => display(m.id)}
            className={"bench-row" + (best && !pending ? " shortest" : "")}
            title={"Afficher les tournées de " + m.name}>
            <div className="bench-method">
              <b>{m.name}</b>
              <span>{r.optimal ? "Optimum prouvé" : m.id === "cw" ? "Référence" : "Réalisable"}
                {" · "}{trucks} camion{trucks > 1 ? "s" : ""}</span>
            </div>
            <Bar title="Distance" value={r.distance} max={longest} text={number(r.distance, 4) + " km"} />
            <Bar title="Temps" value={r.seconds} max={slowest} text={duration(r.seconds)} />
            <span className="bench-gain">{delta == null || m.id === "cw" ? "—" : number(delta) + " %"}</span>
            <ArrowUpRight aria-hidden="true" />
          </button>
        );
      })}
      {commonError && <p role="alert">{errors[0].message}</p>}
      {overLimit && <p className="bench-note">Pour comparer les six méthodes, retiens au maximum {smallestLimit} bacs en augmentant le seuil. Les calculs exacts ont aussi une limite de 5 secondes.</p>}
      {ready.length > 0 && <div className="bench-check"><CheckCircle2 />Capacités et visite unique vérifiées pour chaque solution affichée.</div>}
      <p className="bench-help">Clique sur une ligne pour voir sa tournée. Les barres partent de zéro. Les temps sont indicatifs et incluent Clarke-Wright pour Tabou et RVV.</p>
      <div className="bench-actions">
        <button className="secondary" disabled={pending > 0} onClick={retry}><RefreshCw />Relancer</button>
        <button className="secondary" disabled={pending > 0} onClick={download}><Download />Exporter en JSON</button>
      </div>
    </div>
  );
}
