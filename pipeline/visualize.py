import argparse

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def _hover_label(row):
    parts = []
    for col in ("Song", "Artist", "Title"):
        if col in row and pd.notna(row[col]):
            parts.append(str(row[col]))
    if "Quadrant" in row and pd.notna(row["Quadrant"]):
        parts.append(f"[{row['Quadrant']}]")
    return " — ".join(parts) if parts else "?"


def plot(
    csv_path="merge_tsne.csv",
    color_by="Quadrant",
    out=None,
    title="MERT t-SNE of MERGE",
    radius=None,
    point_size=25,
):
    df = pd.read_csv(csv_path)
    if not {"dim_1", "dim_2"}.issubset(df.columns):
        raise ValueError(f"{csv_path} needs dim_1 and dim_2 columns")
    print(f"[plot] {len(df)} points from {csv_path}")

    fig, ax = plt.subplots(figsize=(11, 8))

    if color_by == "none" or color_by not in df.columns:
        ax.scatter(df["dim_1"], df["dim_2"], s=point_size, alpha=0.75,
                   edgecolors="w", linewidths=0.3, c="steelblue")
    elif pd.api.types.is_numeric_dtype(df[color_by]):
        sc = ax.scatter(df["dim_1"], df["dim_2"], c=df[color_by],
                        cmap="coolwarm", s=point_size, alpha=0.85,
                        edgecolors="w", linewidths=0.3)
        fig.colorbar(sc, ax=ax, label=color_by)
    else:
        cats = df[color_by].astype(str)
        cmap = plt.get_cmap("tab10")
        for i, cat in enumerate(sorted(cats.unique())):
            sub = df[cats == cat]
            ax.scatter(sub["dim_1"], sub["dim_2"], s=point_size, alpha=0.8,
                       color=cmap(i % 10), label=cat,
                       edgecolors="w", linewidths=0.3)
        ax.legend(title=color_by, loc="best", framealpha=0.9)

    ax.set_xlabel("dim_1")
    ax.set_ylabel("dim_2")
    ax.set_title(title)

    xy = df[["dim_1", "dim_2"]].to_numpy(dtype=float)
    if radius is None:
        span = max(np.ptp(xy[:, 0]), np.ptp(xy[:, 1])) or 1.0
        radius = 0.02 * span

    annot = ax.annotate(
        "", xy=(0, 0), xytext=(12, 12), textcoords="offset points",
        bbox=dict(boxstyle="round,pad=0.3", fc="lightyellow", ec="0.4", alpha=0.95),
        arrowprops=dict(arrowstyle="->", color="0.3"),
        zorder=10,
    )
    annot.set_visible(False)

    state = {"idx": None}

    def on_move(event):
        if event.inaxes is not ax or event.xdata is None:
            if annot.get_visible():
                annot.set_visible(False)
                state["idx"] = None
                fig.canvas.draw_idle()
            return

        d2 = (xy[:, 0] - event.xdata) ** 2 + (xy[:, 1] - event.ydata) ** 2
        idx = int(d2.argmin())

        if d2[idx] <= radius ** 2:
            if state["idx"] == idx:
                return
            row = df.iloc[idx]
            annot.xy = (xy[idx, 0], xy[idx, 1])
            annot.set_text(_hover_label(row))
            annot.set_visible(True)
            state["idx"] = idx
            fig.canvas.draw_idle()
        elif annot.get_visible():
            annot.set_visible(False)
            state["idx"] = None
            fig.canvas.draw_idle()

    fig.canvas.mpl_connect("motion_notify_event", on_move)

    plt.tight_layout()

    if out:
        fig.savefig(out, dpi=150, bbox_inches="tight")
        print(f"[plot] saved {out}")

    plt.show()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--csv", default="merge_tsne.csv")
    p.add_argument("--color-by", default="Valence",
                   help="column to colour by (Quadrant, Valence, Arousal, none, ...)")
    p.add_argument("--out", default=None, help="optional PNG save path")
    p.add_argument("--title", default="MERT t-SNE of MERGE")
    p.add_argument("--radius", type=float, default=None,
                   help="hover hit radius in data units (default: 2%% of axis span)")
    p.add_argument("--size", type=float, default=25.0, help="marker size")
    args = p.parse_args()

    plot(
        csv_path=args.csv,
        color_by=args.color_by,
        out=args.out,
        title=args.title,
        radius=args.radius,
        point_size=args.size,
    )