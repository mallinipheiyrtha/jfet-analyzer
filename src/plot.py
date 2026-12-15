"""Plot rendering for the JFET transfer curve (the only I/O-heavy module)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def render_curve(
    points: list[tuple[float, float]],
    out_path: str,
    qpoint: dict | None = None,
) -> str:
    """Save ID (mA) vs VGS (V) to ``out_path`` and return the path."""
    vgs_v = [p[0] for p in points]
    id_ma = [p[1] for p in points]

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    ax.plot(vgs_v, id_ma, color="#1f77b4", linewidth=2.0, label="Shockley transfer")

    if qpoint is not None:
        q_vgs = qpoint["vgsq_v"]
        q_id = qpoint["idq_ma"]
        ax.scatter([q_vgs], [q_id], color="#d62728", zorder=5, label="Q-point")
        ax.annotate(
            f"Q ({q_vgs:.2f} V, {q_id:.2f} mA)",
            xy=(q_vgs, q_id),
            xytext=(12, -22),
            textcoords="offset points",
            fontsize=9,
            color="#d62728",
        )
        status = qpoint["status"]
        if status.startswith("WARNING:"):
            status = "WARNING:\n" + status.split(":", 1)[1].strip()
        summary = "\n".join(
            [
                "Q-point",
                f"VGSQ = {q_vgs:.2f} V",
                f"IDQ  = {q_id:.2f} mA",
                f"VDSQ = {qpoint['vdsq_v']:.2f} V",
                f"gm   = {qpoint['gm_ms']:.2f} mS",
                f"PD   = {qpoint['pd_mw']:.2f} mW",
                status,
            ]
        )
        ax.text(
            0.98,
            0.04,
            summary,
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=8,
            family="monospace",
            bbox=dict(
                boxstyle="round,pad=0.4",
                facecolor="white",
                edgecolor="#999999",
                alpha=0.92,
            ),
        )

    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.set_title("N-channel JFET transfer characteristic")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")

    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(target, dpi=150)
    plt.close(fig)
    return str(target)
