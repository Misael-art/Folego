"""Report the retained QA workspaces without changing the checkout."""
from pathlib import Path

from ..adapters import qa_workspaces as backend


def status(root: Path) -> dict:
    try:
        report = backend.inventory(root)
    except (OSError, backend.WorkspaceError) as exc:
        return dict(state="desconhecido", detail=str(exc))
    state = "parcial" if report["partial"] else "pressao" if report["pressure"] else "ok"
    mib = report["bytes"] / 1024**2
    qualifier = "ao menos " if report["partial"] else ""
    return dict(report, state=state,
                detail=(f"{report['count']}/{backend.MAX_RETAINED} espaços de QA, "
                        f"{qualifier}{mib:.0f} MiB medidos. "
                        f"{len(report['releasable'])} resultados superados para revisão."))
