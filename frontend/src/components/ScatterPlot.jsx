import { useEffect, useMemo, useRef, useState } from "react";
import { categoryColors } from "../data/fetchData";

export default function ScatterPlot({ tracks, selectedTrack, onSelect }) {
  const canvasRef = useRef(null);
  const wrapRef = useRef(null);
  const [size, setSize] = useState({ width: 900, height: 540 });
  const [hovered, setHovered] = useState(null);
  const [view, setView] = useState({ scale: 1, x: 0, y: 0 });
  const [drag, setDrag] = useState(null);
  const movedRef = useRef(false);

  const bounds = useMemo(() => {
    if (!tracks.length) return { minX: -4, maxX: 4, minY: -4, maxY: 4 };

    const xs = tracks.map((t) => t.dim_1);
    const ys = tracks.map((t) => t.dim_2);
    const padX = Math.max((Math.max(...xs) - Math.min(...xs)) * 0.08, 0.5);
    const padY = Math.max((Math.max(...ys) - Math.min(...ys)) * 0.08, 0.5);

    return {
      minX: Math.min(...xs) - padX,
      maxX: Math.max(...xs) + padX,
      minY: Math.min(...ys) - padY,
      maxY: Math.max(...ys) + padY,
    };
  }, [tracks]);

  useEffect(() => {
    if (!wrapRef.current) return;

    const observer = new ResizeObserver(([entry]) => {
      setSize({
        width: entry.contentRect.width,
        height: Math.max(420, entry.contentRect.height),
      });
    });

    observer.observe(wrapRef.current);
    return () => observer.disconnect();
  }, []);

  const toScreen = (track) => {
    const padding = 34;
    const baseX =
      padding +
      ((track.dim_1 - bounds.minX) / (bounds.maxX - bounds.minX)) *
        (size.width - padding * 2);
    const baseY =
      size.height -
      padding -
      ((track.dim_2 - bounds.minY) / (bounds.maxY - bounds.minY)) *
        (size.height - padding * 2);

    return {
      x: (baseX - size.width / 2) * view.scale + size.width / 2 + view.x,
      y: (baseY - size.height / 2) * view.scale + size.height / 2 + view.y,
    };
  };

  // Prevent page from scrolling while using mousewheel to zoom
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const onWheel = (event) => {
      event.preventDefault();

      const factor = event.deltaY < 0 ? 1.12 : 0.89;

      setView((current) => ({
        ...current,
        scale: Math.min(5, Math.max(0.5, current.scale * factor)),
      }));
    };

    canvas.addEventListener("wheel", onWheel, { passive: false });

    return () => canvas.removeEventListener("wheel", onWheel);
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const dpr = window.devicePixelRatio || 1;
    canvas.width = size.width * dpr;
    canvas.height = size.height * dpr;

    const ctx = canvas.getContext("2d");
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, size.width, size.height);

    ctx.strokeStyle = "#e8e8e5";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(size.width / 2, 18);
    ctx.lineTo(size.width / 2, size.height - 18);
    ctx.moveTo(18, size.height / 2);
    ctx.lineTo(size.width - 18, size.height / 2);
    ctx.stroke();

    for (const track of tracks) {
      const point = toScreen(track);

      if (
        point.x < -8 ||
        point.x > size.width + 8 ||
        point.y < -8 ||
        point.y > size.height + 8
      ) {
        continue;
      }

      const isSelected = selectedTrack?.id === track.id;

      ctx.beginPath();
      ctx.arc(point.x, point.y, isSelected ? 5.5 : 3.2, 0, Math.PI * 2);
      ctx.fillStyle = categoryColors[track.Quadrant] || "#888";
      ctx.globalAlpha = isSelected ? 1 : 0.78;
      ctx.fill();

      if (isSelected) {
        ctx.globalAlpha = 1;
        ctx.strokeStyle = "#202020";
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }
    }

    ctx.globalAlpha = 1;
  }, [tracks, size, bounds, view, selectedTrack]);

  function nearestPoint(event) {
    const rect = canvasRef.current.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;

    let nearest = null;
    let distance = 13;

    for (const track of tracks) {
      const point = toScreen(track);
      const d = Math.hypot(point.x - x, point.y - y);

      if (d < distance) {
        distance = d;
        nearest = track;
      }
    }

    return nearest;
  }

  function handlePointerDown(event) {
    if (event.button !== 0) return;

    movedRef.current = false;

    setDrag({
      x: event.clientX,
      y: event.clientY,
      originX: view.x,
      originY: view.y,
    });

    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function handlePointerMove(event) {
    if (drag) {
      const dx = event.clientX - drag.x;
      const dy = event.clientY - drag.y;

      if (Math.hypot(dx, dy) > 4) {
        movedRef.current = true;

        setView((current) => ({
          ...current,
          x: drag.originX + dx,
          y: drag.originY + dy,
        }));
      }

      return;
    }

    setHovered(nearestPoint(event));
  }

  function handlePointerUp(event) {
    // Select track only if this interaction was a click and not a drag
    if (drag && !movedRef.current) {
      const point = nearestPoint(event);

      if (point) {
        onSelect(point);
      }
    }

    setDrag(null);
    movedRef.current = false;
  }

  const hoverPosition =
    hovered && canvasRef.current
      ? (() => {
          const p = toScreen(hovered);

          return {
            left: Math.min(size.width - 180, Math.max(8, p.x + 12)),
            top: Math.max(8, p.y - 54),
          };
        })()
      : null;

  return (
    <div className="plot-wrap" ref={wrapRef}>
      <canvas
        ref={canvasRef}
        className={drag ? "plot-canvas dragging" : "plot-canvas"}
        style={{ width: "100%", height: "100%" }}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={() => {
          setDrag(null);
          movedRef.current = false;
        }}
        onPointerLeave={() => setHovered(null)}
      />

      {hovered && hoverPosition && !drag && (
        <div className="plot-tooltip" style={hoverPosition}>
          <strong>{hovered.Song}</strong>
          <span>{hovered.Genres} · {hovered.Quadrant}</span>
        </div>
      )}

      <div className="plot-controls">
        <button onClick={() => setView({ scale: 1, x: 0, y: 0 })}>
          Resetuj widok
        </button>
        <span>zoom: scroll · przesuwanie: kliknięcie+przeciąganie</span>
      </div>
    </div>
  );
}
