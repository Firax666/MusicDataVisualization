import { useEffect, useMemo, useState } from "react";
import ScatterPlot from "./components/ScatterPlot.jsx";
import StatCard from "./components/StatCard.jsx";
import { getDatasetInfo, getTracks } from "./data/dataProvider.js";
import { categoryColors, categoryLabels } from "./data/fetchData.js";

export default function App() {
  const [tracks, setTracks] = useState([]);
  const [datasetInfo, setDatasetInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [selectedTrack, setSelectedTrack] = useState(null);

  useEffect(() => {
    Promise.all([getTracks(), getDatasetInfo()])
      .then(([data, info]) => {
        setTracks(data);
        setDatasetInfo(info);
      })
      .finally(() => setLoading(false));
  }, []);

  const filteredTracks = useMemo(() => tracks.filter((track) => {
    const matchesCategory = category === "all" || track.Quadrant === category;
    const matchesQuery = track.Song.toLowerCase().includes(query.toLowerCase());
    return matchesCategory && matchesQuery;
  }), [tracks, category, query]);

  const genreCount = new Set(tracks.map((track) => track.Genres).filter(Boolean)).size;
  const categoryCount = new Set(tracks.map((track) => track.Quadrant).filter(Boolean)).size;

  function selectCategory(value) {
    setCategory(value);
    setSelectedTrack(null);
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <h1>Mapa emocji w muzyce</h1>
        </div>
        <div className="model-tag">
          <span>Model</span>
          <a
            href="https://huggingface.co/m-a-p/MERT-v1-330M"
            target="_blank"
            rel="noopener noreferrer"
            title="View MERT-v1-330M on Hugging Face"
          >
            {datasetInfo?.model || "MERT-v1-330M"}
          </a>
        </div>
      </header>

      <section className="stats-grid" aria-label="Statystyki zbioru">
        <StatCard label="Liczba utworów" value={tracks.length.toLocaleString("pl-PL")} />
        <StatCard label="Liczba kategorii" value={categoryCount} />
        <StatCard label="Liczba gatunków" value={genreCount} />
        <StatCard label="Metoda redukcji" value={datasetInfo?.method || "—"} detail="Wymiar: 2D" />
      </section>

      <section className="main-panel">
        <div className="panel-heading">
          <div>
            <h2>Mapa utworów</h2>
            <p>Każdy punkt reprezentuje jeden utwór w przestrzeni 2D.</p>
          </div>
          <span className="data-source">{datasetInfo?.source || "Ładowanie danych…"}</span>
        </div>

        <div className="filters">
          <label className="search-field">
            <span>Szukaj utworu</span>
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Wpisz nazwę utworu…"
            />
          </label>
          <label className="category-field">
            <span>Kategoria</span>
            <select value={category} onChange={(event) => selectCategory(event.target.value)}>
              <option value="all">Wszystkie</option>
              {Object.entries(categoryLabels).map(([key, label]) => (
                <option value={key} key={key}>{label}</option>
              ))}
            </select>
          </label>
          <div className="result-count">{filteredTracks.length.toLocaleString("pl-PL")} wyników</div>
        </div>

        <div className="legend">
          {Object.entries(categoryLabels).map(([key, label]) => (
            <button
              className={category !== "all" && category !== key ? "legend-item muted" : "legend-item"}
              key={key}
              onClick={() => selectCategory(category === key ? "all" : key)}
            >
              <i style={{ backgroundColor: categoryColors[key] }} />
              {label}
            </button>
          ))}
        </div>

        {loading ? (
          <div className="loading-state">Ładowanie danych…</div>
        ) : (
          <ScatterPlot
            tracks={filteredTracks}
            selectedTrack={selectedTrack}
            onSelect={setSelectedTrack}
          />
        )}
      </section>

      <section className="bottom-grid">
        <div className="info-panel">
          <h2>Wybrany utwór</h2>
          {selectedTrack ? (
            <div className="track-details">
              <strong>{selectedTrack.Song}</strong>
              <dl>
                <div><dt>Gatunek</dt><dd>{selectedTrack.Genres || "Brak danych"}</dd></div>
                <div><dt>Kategoria</dt><dd>{categoryLabels[selectedTrack.Quadrant] || selectedTrack.Quadrant || "Brak danych"}</dd></div>
                <div><dt>Współrzędna X</dt><dd>{selectedTrack.dim_1.toFixed(3)}</dd></div>
                <div><dt>Współrzędna Y</dt><dd>{selectedTrack.dim_2.toFixed(3)}</dd></div>
              </dl>
            </div>
          ) : (
            <p className="empty-state">Wybierz punkt na mapie, aby zobaczyć szczegóły utworu.</p>
          )}
        </div>

        <div className="info-panel">
          <h2>Informacje o danych</h2>
          <dl className="dataset-details">
            <div><dt>Źródło</dt><dd>{datasetInfo?.source || "—"}</dd></div>
            <div><dt>Model enkodera</dt><dd>{datasetInfo?.model || "—"}</dd></div>
            <div><dt>Metoda redukcji</dt><dd>{datasetInfo?.method || "—"}</dd></div>
            <div><dt>Pola współrzędnych</dt><dd>dim_1, dim_2</dd></div>
          </dl>
        </div>
      </section>

      <footer>v0.1 (prototyp)</footer>
    </main>
  );
}
