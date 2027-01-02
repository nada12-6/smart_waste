import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import bg from "./map.webp";
import { point, Point, Scenario, timeline } from "./solver";
import { Layers, LocateFixed, Plus, Minus } from "lucide-react";
export const colors = [
  "#07965b",
  "#2473ed",
  "#f07822",
  "#8b51dd",
  "#db436c",
  "#0097af",
  "#a77039",
  "#4f62ba",
  "#b2a400",
  "#9f4889",
];
export function truck(c: string) {
  return `<svg width="54" height="38" viewBox="0 0 64 42" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M4 10L10 3H40L44 9V31H4Z" fill="${c}" stroke="#17382f" stroke-width="1.3"/><path d="M5 10L11 4H39L43 10Z" fill="white" opacity=".38"/><path d="M6 27H43V32H6Z" fill="#142f35" opacity=".45"/><path d="M44 12H54L61 22V33H44Z" fill="#f7fafc" stroke="#273d45" stroke-width="1.6"/><path d="M47 15H53L58 22H47Z" fill="#314655"/><path d="M5 32H62" stroke="#213343" stroke-width="4"/><path d="M58 28H62" stroke="#fac751" stroke-width="3"/>
${[13, 25, 51].map((x) => `<circle cx="${x}" cy="34" r="6" fill="#202c37"/><circle cx="${x}" cy="34" r="3" fill="#cbd6dc"/>`).join("")}
<path d="M18 20L23 12L26 16M26 16V13M26 16H23M28 17L32 24H26M26 24L28 22M26 24L28 26M23 24H16L18 20M18 20L15 21M18 20L19 23" stroke="white" stroke-width="1.65" stroke-linejoin="round"/></svg>`;
}
const binSvg =
  '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" stroke-linejoin="round" stroke-linecap="round" stroke-width="2"><path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/></svg>';
const warehouse =
  '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2"><path d="M2 21V8L12 3L22 8V21H2ZM6 21V11H18V21M6 15H18M6 18H18"/></svg>';
const icon = (html: string, w: number, h = w) =>
  L.divIcon({ html, className: "custom", iconSize: [w, h] });
type Props = {
  s: Scenario;
  legs: ReturnType<typeof timeline>;
  time: number;
  move: (id: number, p: Point) => void;
  select: (id: number) => void;
  hidden: number[];
  add: boolean;
};
export default function MapView({
  s,
  legs,
  time,
  move,
  select,
  hidden,
  add,
}: Props) {
  const ref = useRef<HTMLDivElement>(null),
    map = useRef<L.Map>(),
    trucks = useRef<L.Marker[]>([]),
    pins = useRef<Record<number, L.Marker>>({});
  const [osm, setOsm] = useState(false),
    [notice, setNotice] = useState("");
  const fitRef = useRef(fit);
  fitRef.current = fit;
  const funcs = useRef({ move, select, add });
  funcs.current = { move, select, add };
  function fit() {
    const m = map.current!;
    const bounds = L.latLngBounds([s.depot, ...s.bins]);
    m.fitBounds(bounds, {
      maxZoom: 14.5,
      // Les indicateurs sont désormais au-dessus de la carte.
      paddingTopLeft: [m.getSize().x < 600 ? 25 : 55, 44],
      paddingBottomRight: [m.getSize().x < 600 ? 54 : 78, 108],
      animate: false,
    });
  }
  useEffect(() => {
    const m = (map.current = L.map(ref.current!, {
      zoomControl: false,
      zoomSnap: 0.05,
      zoomDelta: 0.5,
      minZoom: 11,
      maxZoom: 18,
      attributionControl: false,
    }));
    m.on("click", (e) => {
      if (funcs.current.add) funcs.current.move(-1, e.latlng);
    });
    const resize = new ResizeObserver(() => {
      m.invalidateSize();
      fitRef.current();
    });
    resize.observe(ref.current!);
    fit();
    return () => {
      resize.disconnect();
      m.remove();
    };
  }, []);
  useEffect(() => {
    fit();
  }, [s.seed, s.bins.length]);
  useEffect(() => {
    const m = map.current!,
      layer = L.layerGroup().addTo(m);
    if (osm) {
      let fails = 0;
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
      })
        .on("tileerror", () => {
          if (++fails >= 3) {
            setOsm(false);
            setNotice("Carte en ligne indisponible · retour au plan illustré");
          }
        })
        .addTo(layer);
    } else {
      for (const offset of [-100, 100]) {
        L.imageOverlay(
          bg,
          L.latLngBounds(point(0, 100 + offset), point(100, offset)),
          { interactive: false, pane: "tilePane" },
        ).addTo(layer);
      }
      L.imageOverlay(bg, L.latLngBounds(point(0, 100), point(100, 0)), {
        interactive: false,
        pane: "tilePane",
      }).addTo(layer);
      for (const [name, x, y] of [
        ["Guéliz", 22, 40],
        ["Majorelle", 40, 19],
        ["Hivernage", 18, 62],
        ["Médina", 86, 66],
        ["Koutoubia", 73, 74],
      ] as const) {
        L.marker(point(x, y), {
          interactive: false,
          keyboard: false,
          zIndexOffset: -2000,
          icon: icon('<div class="area">' + name + "</div>", 100, 20),
        }).addTo(layer);
      }
    }
    return () => {
      m.removeLayer(layer);
    };
  }, [osm]);
  useEffect(() => {
    const m = map.current!,
      group = L.layerGroup().addTo(m);
    const assignment = new Map<number, number>();
    pins.current = {};
    trucks.current = [];
    legs.forEach((r, k) => {
      if (r.length < 2 || hidden.includes(k)) return;
      const path = [s.depot, ...r.map((l) => l.to)];
      L.polyline(path, { weight: 8, color: "white", interactive: false }).addTo(
        group,
      );
      L.polyline(path, {
        weight: 4.5,
        color: colors[k],
        interactive: false,
      }).addTo(group);
      r.forEach((l) => {
        if (l.id) assignment.set(l.id, k);
      });
      trucks.current[k] = L.marker(s.depot, {
        interactive: false,
        keyboard: false,
        zIndexOffset: 3000,
        icon: icon('<div class="van">' + truck(colors[k]) + "</div>", 54, 38),
      }).addTo(group);
    });
    for (const b of s.bins) {
      const k = assignment.get(b.id),
        active = b.fill >= s.threshold;
      if (active && k === undefined && legs.length) continue;
      const size = active ? (s.bins.length > 75 ? 20 : 29) : 19;
      const color =
        k === undefined ? (active ? "#e19425" : "#929a99") : colors[k];
      const marker = L.marker(b, {
        draggable: true,
        title: "Bac " + b.id,
        icon: icon(
          `<div class="pin" style="background:${color}">${binSvg}</div>`,
          size,
        ),
      })
        .bindTooltip(
          "Bac " +
            b.id +
            " · " +
            b.fill +
            " %" +
            (k !== undefined ? " · Camion " + (k + 1) : ""),
          { direction: "top", offset: [0, -12] },
        )
        .addTo(group);
      marker.on("dragend", () => funcs.current.move(b.id, marker.getLatLng()));
      marker.on("click", () => funcs.current.select(b.id));
      pins.current[b.id] = marker;
    }
    const depot = L.marker(s.depot, {
      draggable: true,
      zIndexOffset: 1600,
      icon: icon(
        '<div class="depot">' + warehouse + '</div><b class="tag">Dépôt</b>',
        44,
      ),
    })
      .bindTooltip("Déplacer le dépôt")
      .addTo(group);
    depot.on("dragend", () => funcs.current.move(0, depot.getLatLng()));
    return () => {
      m.removeLayer(group);
    };
  }, [s, legs, hidden]);
  useEffect(() => {
    legs.forEach((r, k) => {
      const v = trucks.current[k];
      if (!v) return;
      const l = r.find((x) => x.end > time);
      const el = v.getElement()!;
      el.style.visibility = l ? "visible" : "hidden";
      if (l) {
        const t = Math.max(
          0,
          Math.min(1, (time - l.start) / (l.arrival - l.start || 1)),
        );
        v.setLatLng([
          l.from.lat + t * (l.to.lat - l.from.lat),
          l.from.lng + t * (l.to.lng - l.from.lng),
        ]);
        el.firstElementChild!.classList.toggle("flip", l.to.lng < l.from.lng);
      }
      for (const a of r)
        pins.current[a.id]
          ?.getElement()
          ?.classList.toggle("done", time >= a.arrival);
    });
  }, [time, legs, hidden]);
  return (
    <>
      {/* Leaflet ajoute ses propres classes au montage. Garder className stable. */}
      <div ref={ref} className="absolute inset-0" data-adding={add} />
      <div className="tools">
        <button
          title="Changer de fond de carte"
          onClick={() => {
            setOsm(!osm);
            setNotice("");
          }}
        >
          <Layers size={19} />
          {osm ? "Plan illustré" : "OpenStreetMap"}
        </button>
        <div>
          <button title="Zoom avant" onClick={() => map.current!.zoomIn(0.5)}>
            <Plus />
          </button>
          <button
            title="Zoom arrière"
            onClick={() => map.current!.zoomOut(0.5)}
          >
            <Minus />
          </button>
        </div>
        <button title="Recentrer" onClick={fit}>
          <LocateFixed />
        </button>
      </div>
      <div className="attribution">
        {osm ? (
          <a href="https://www.openstreetmap.org/copyright">
            © OpenStreetMap contributors
          </a>
        ) : (
          notice || "Plan illustré · positions indicatives"
        )}
      </div>
    </>
  );
}
