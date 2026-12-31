export type Status = "open" | "closed" | "stale";
export type Want = "bike" | "dock";
export type Station = { station_id: string; name: string; bikes_now: number; status: Status };
export type Prediction = { name: string; status: Status; minutes: number; want: Want; now: number; chance: number | null };

type Reply = {
  name: string;
  status: Status;
  minutes: number;
  bikes_now?: number;
  docks_now?: number;
  chance_of_bike?: number | null;
  chance_of_dock?: number | null;
};

async function get<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Request failed: ${response.status}`);
  return response.json();
}

export async function getStations(): Promise<Station[]> {
  return (await get<{ stations: Station[] }>("/api/stations")).stations;
}

export async function getPrediction(id: string, minutes: number, want: Want): Promise<Prediction> {
  const path = want === "bike" ? "predict" : "return";
  const r = await get<Reply>(`/api/${path}?station_id=${id}&minutes=${minutes}`);
  const now = (want === "bike" ? r.bikes_now : r.docks_now) ?? 0;
  const chance = (want === "bike" ? r.chance_of_bike : r.chance_of_dock) ?? null;
  return { name: r.name, status: r.status, minutes: r.minutes, want, now, chance };
}
