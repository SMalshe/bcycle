"use client";

import { useEffect, useState } from "react";
import { getPrediction, getStations, type Prediction, type Station, type Want } from "../lib/api";

export default function Home() {
  const [stations, setStations] = useState<Station[]>([]);
  const [search, setSearch] = useState("");
  const [picked, setPicked] = useState<Station | null>(null);
  const [minutes, setMinutes] = useState(30);
  const [want, setWant] = useState<Want>("bike");
  const [result, setResult] = useState<Prediction | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    getStations().then(setStations).catch(() => setError(true));
  }, []);

  useEffect(() => {
    if (!picked) return;
    let current = true; // ignore a slow answer for a station you already left
    setResult(null);
    setError(false);
    getPrediction(picked.station_id, minutes, want)
      .then((r) => current && setResult(r))
      .catch(() => current && setError(true));
    return () => {
      current = false;
    };
  }, [picked, minutes, want]);

  const matches = stations.filter((s) => s.name.toLowerCase().includes(search.toLowerCase()));

  return (
    <main>
      <h1>Will there be a BCycle?</h1>

      <label htmlFor="search">Find a station</label>
      <input id="search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Try Mifflin" />
      <ul>
        {matches.slice(0, 6).map((s) => (
          <li key={s.station_id}>
            <button onClick={() => setPicked(s)} aria-pressed={picked?.station_id === s.station_id}>
              {s.name}
            </button>
          </li>
        ))}
      </ul>

      <div role="group" aria-label="What do you need">
        <button onClick={() => setWant("bike")} aria-pressed={want === "bike"}>
          Get a bike
        </button>
        <button onClick={() => setWant("dock")} aria-pressed={want === "dock"}>
          Return a bike
        </button>
      </div>

      <div role="group" aria-label="How soon">
        {[30, 60].map((m) => (
          <button key={m} onClick={() => setMinutes(m)} aria-pressed={minutes === m}>
            In {m} min
          </button>
        ))}
      </div>

      <section aria-live="polite">
        {error && <p>Something went wrong. Please try again in a minute.</p>}
        {!error && picked && !result && <p>Checking...</p>}
        {!error && result && <Result r={result} />}
      </section>

      <footer>
        Unofficial. A bike shown here may still be unusable. Bike-share data by CityBikes contributors and
        available from <a href="https://data.citybik.es">https://data.citybik.es</a>.
      </footer>
    </main>
  );
}

function Result({ r }: { r: Prediction }) {
  if (r.status === "closed") return <p>{r.name} is closed right now.</p>;
  if (r.status === "stale" || r.chance === null)
    return <p>BCycle&apos;s data is out of date, so we can&apos;t predict right now.</p>;
  const thing = r.want === "bike" ? "a bike" : "an empty dock";
  return (
    <>
      <p className="chance">{Math.min(99, Math.max(1, Math.round(r.chance * 100)))}%</p>
      <p>
        chance of {thing} at {r.name} in {r.minutes} minutes. {r.want === "bike" ? "Bikes" : "Empty docks"} there now:{" "}
        {r.now}.
      </p>
    </>
  );
}
