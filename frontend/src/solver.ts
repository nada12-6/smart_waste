export type Point = { lat: number; lng: number };
export type Bin = Point & { id: number; fill: number };
export type Scenario = {
  depot: Point;
  bins: Bin[];
  caps: number[];
  threshold: number;
  capacity: number;
  seed: number;
};
export type Result = {
  method: string; routes: number[][]; distance: number; seconds: number;
  optimal?: boolean; status?: string;
};
export type Outcome = Result | {
  method: string; status: "limit" | "error"; message: string; seconds?: number;
};
export type Algorithm = { id: string; name: string; maxBins?: number; seconds?: number };
export const methodId = (value: number | string) =>
  typeof value === "number" ? (["cw", "tabou", "rvv"][value] ?? "cw") : value;
export const point = (x: number, y: number) => ({
  lat: 31.632 + (50 - y) * 0.00135,
  lng: -8.006 + (x - 50) * 0.00236,
});
export const dist = (a: Point, b: Point) =>
  111.195 *
  Math.hypot(
    a.lat - b.lat,
    (a.lng - b.lng) * Math.cos((31.63 * Math.PI) / 180),
  );
export const demand = (s: Scenario, b: Bin) => (b.fill * s.capacity) / 100;
export const selected = (s: Scenario) =>
  s.bins.filter((b) => b.fill >= s.threshold);
export const initial: Scenario = {
  depot: { lat: 31.632, lng: -8.006 },
  caps: [800, 850, 900],
  seed: 42,
  capacity: 150,
  threshold: 70,
  bins: [],
};
export function timeline(s: Scenario, res: Result) {
  return res.routes.map((ids) => {
    let t = 0,
      from: Point = s.depot;
    return [...ids, 0].map((id) => {
      const to = id ? s.bins.find((b) => b.id === id)! : s.depot;
      const start = t,
        arrival = t + dist(from, to) * 180;
      t = arrival + (id ? 30 : 0);
      const leg = { from, to, start, arrival, end: t, id };
      from = to;
      return leg;
    });
  });
}
