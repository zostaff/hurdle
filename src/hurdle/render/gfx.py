"""Optional Agg figure and terminal image transports, entirely local."""

import base64
import io
import os

import numpy as np

from hurdle.audit import AuditResult

from .panels import heatmaps, surface


def backend(mode: str, plain: bool) -> str:
    if plain:
        return "none" if mode == "none" else "ansi"
    if mode != "auto":
        return mode
    if os.getenv("KITTY_WINDOW_ID") or os.getenv("TERM") == "xterm-kitty":
        return "kitty"
    if os.getenv("TERM_PROGRAM") == "iTerm.app":
        return "iterm"
    return "ansi"


def figure(a: AuditResult) -> bytes:
    try:
        from matplotlib import rc_context
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure
    except ImportError as exc:
        raise ValueError("image rendering requires hurdle-quant[plots]") from exc
    with rc_context(
        {
            "text.color": "#d6dae0",
            "axes.labelcolor": "#b9bdc7",
            "xtick.color": "#abb1bb",
            "ytick.color": "#abb1bb",
            "axes.edgecolor": "#454750",
            "axes.facecolor": "#08090c",
            "font.size": 8,
            "figure.facecolor": "#060709",
        }
    ):
        fig = Figure(figsize=(12, 5.4), dpi=140)
        FigureCanvasAgg(fig)
        layout = fig.add_gridspec(
            3,
            2,
            width_ratios=[1.05, 1],
            wspace=0.22,
            hspace=0.95,
            bottom=0.11,
            top=0.95,
            left=0.035,
            right=0.94,
        )
        ax = fig.add_subplot(layout[:, 0], projection="3d", computed_zorder=False)
        logs, sr, z = surface(a.T, 90, 65)
        x, y = np.meshgrid(logs, sr)
        ax.plot_surface(
            x,
            y,
            z,
            cmap="plasma",
            rstride=1,
            cstride=1,
            linewidth=0.1,
            edgecolor="#ffffff18",
            alpha=0.9,
            zorder=2,
        )
        ax.contourf(x, y, z, zdir="z", offset=0, cmap="plasma", levels=24, alpha=0.29)
        ax.contour(x, y, z, levels=[0.95], colors=["#57d66b"], linewidths=2, zorder=4)
        ax.contour(
            x, y, z, levels=[0.95], zdir="z", offset=0, colors=["#57d66b"], zorder=3
        )
        px = np.log10(a.n_trials)
        pz = a.dsr
        ax.plot([px, px], [a.sr, a.sr], [0, pz], color="#56d6df", zorder=6)
        ax.scatter(px, a.sr, pz, color="#56d6df", s=30, zorder=7)
        ax.text(
            px,
            a.sr,
            pz + 0.06,
            f"you are here: DSR {a.dsr:.2f}",
            color="#78e6ec",
            zorder=8,
            bbox={"facecolor": "#060709", "alpha": 0.8, "edgecolor": "none"},
        )
        ax.set(
            xlabel="ideas tried", ylabel="backtest Sharpe", zlabel="DSR", zlim=(0, 1)
        )
        ax.set_xticks(range(1, 6), ["10", "100", "1K", "10K", "100K"])
        ax.view_init(27, -51)
        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.pane.set_facecolor("#101119")
            axis.pane.set_edgecolor("#323640")
        ax.set_title("green contour = DSR 0.95 (pass line)", color="#57d66b")
        for i, p in enumerate(heatmaps(a)):
            right = fig.add_subplot(layout[i, 1])
            im = right.pcolormesh(
                p.x, p.y, p.values, cmap="plasma", vmin=0, vmax=p.vmax, shading="auto"
            )
            right.contour(
                p.x, p.y, p.values, levels=p.contours, colors="white", linewidths=0.65
            )
            right.scatter(
                *p.marker, color="#62e0ea", s=19, edgecolors="white", linewidth=0.7
            )
            right.set(xlabel=p.xlabel, ylabel=p.ylabel)
            right.set_title(p.title, loc="left", fontsize=9)
            right.text(
                0.99,
                0.06,
                p.caption,
                transform=right.transAxes,
                ha="right",
                fontsize=8,
                bbox={"facecolor": "#090a0d", "alpha": 0.8, "edgecolor": "none"},
            )
            fig.colorbar(im, ax=right, pad=0.018, aspect=12)
        out = io.BytesIO()
        fig.savefig(out, format="png")
        return out.getvalue()


def inline(png: bytes, mode: str) -> str:
    data = base64.b64encode(png).decode("ascii")
    if mode == "iterm":
        return f"\033]1337;File=inline=1;width=102;height=24;preserveAspectRatio=0:{data}\a"
    parts = [data[i : i + 4096] for i in range(0, len(data), 4096)]
    return "".join(
        f"\033_G{'a=T,f=100,c=102,r=24,C=1,' if i == 0 else ''}m={int(i + 1 < len(parts))};{part}\033\\"
        for i, part in enumerate(parts)
    )
