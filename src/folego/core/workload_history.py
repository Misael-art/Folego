"""Human and machine summaries of measured workload. No I/O."""
import math


def _stats(values):
    known = sorted(v for v in values if type(v) in (int, float) and math.isfinite(v))
    if not known:
        return {"samples": 0}
    return {"samples": len(known), "min": known[0], "max": known[-1],
            "p95": known[math.ceil(len(known) * .95) - 1]}


def summarize(rows):
    """Aggregate a *single boot/window*. Missing fields in legacy rows stay missing."""
    fields = ("gui_tick_delay_ms", "gui_delay_peak_ms", "kwin_reply_ms", "collector_read_ms", "process_scan_ms", "tmpfs_scan_ms", "mem_available_kb", "psi_cpu_avg10", "psi_mem_avg10",
              "psi_io_avg10", "temperature_c")
    result = {k: _stats(row.get(k) for row in rows) for k in fields}
    for key in ("cpu_pct", "rss_kb", "io_write_bps"):
        result["monitor_" + key] = _stats((r.get("monitor") or {}).get(key) for r in rows)
    agents = {}
    for provider in sorted({key for row in rows for key in (row.get("agents") or {})}):
        found = [r["agents"][provider] for r in rows if provider in (r.get("agents") or {})]
        if found:
            group = {k: _stats(v.get(k) for v in found) for k in ("procs", "rss_kb", "top")}
            for field, count in (("cpu_pct", "cpu_measured"), ("io_read_bps", "io_read_measured"),
                                 ("io_write_bps", "io_write_measured")):
                group[field] = _stats(v.get(field) for v in found if v.get(count) == v.get("procs"))
            agents[provider] = group
    scopes = {}
    for row in rows:
        for group in row.get("scopes") or []:
            scopes.setdefault(group["unit"], []).append(group)
    return {"samples": len(rows), "agents": agents,
            "scopes": {unit: {key: _stats(v.get(key) for v in group) for key in ("memory_bytes", "cpu_pct")}
                       for unit, group in scopes.items()}, **result}


def describe(row):
    def number(value, scale=1):
        return "?" if value is None else f"{value / scale:.1f}"

    lines = [f"RAM disponível {number(row.get('mem_available_kb'), 1024**2)} GiB · "
             f"temperatura {number(row.get('temperature_c'))} °C",
             "Espera em 10 s · " + " · ".join(f"{label} {number(row.get(key))}%"
              for label, key in (("CPU", "psi_cpu_avg10"), ("RAM", "psi_mem_avg10"), ("I/O", "psi_io_avg10")))]
    if activity := row.get("swap_activity"):
        lines.append(f"Swap em {activity['seconds']:g} s · {activity['in']} páginas lidas · "
                     f"{activity['out']} gravadas")
    for item in row.get("consumers") or []:
        owner = item.get("agent") or "agente não identificado"
        group = item["sid"] if item.get("leader_start") else "não confirmada"
        lines.append(f"{item['name']} (PID {item['pid']}) · {item['cpu']:g}% de uma CPU · "
                     f"sessão {group} · grupo {item['group']} · {owner}")
    if video := desktop_text(row):
        lines.append(video)
    if "fan_status" in row:
        lines.append(fan_text(row))
    frequencies = row.get("cpu_frequency_khz")
    if frequencies and all(type(v) is int and v > 0 for v in frequencies):
        lines.append(f"Frequência informada pela CPU · {min(frequencies)/1000:.0f} a "
                     f"{max(frequencies)/1000:.0f} MHz em {len(frequencies)} CPUs lógicas")
    if row.get("cpu_frequency_state") == "low":
        lines.append("Queda sustentada de frequência sob carga.")
    elif row.get("cpu_frequency_state") == "floor":
        lines.append("CPU na faixa mínima. Ainda não há demanda medida suficiente para confirmar a queda.")
    elif row.get("cpu_frequency_state") == "recovering":
        lines.append("CPU em recuperação. Aguarde a estabilização antes de novas cargas.")
    for name, agent in (row.get("agents") or {}).items():
        count = agent["procs"]
        lines.append(f"{name} · {agent['top']} raiz(es), {count} processos · "
                     f"RSS somada {number(agent['rss_kb'], 1024)} MiB · CPU {number(agent.get('cpu_pct'))}% de um núcleo")
        if agent.get("cpu_measured") != count:
            lines.append(f"  Cobertura de CPU {agent.get('cpu_measured', '?')}/{count} processos")
        for label, direction in (("Leitura", "read"), ("Escrita", "write")):
            measured = agent.get(f"io_{direction}_measured")
            coverage = "desconhecida" if measured is None else f"{measured}/{count}"
            lines.append(f"  {label} {number(agent.get(f'io_{direction}_bps'), 1024)} KiB/s · cobertura {coverage}")
    if row.get("gui_delay_peak_ms") is not None or "kwin_reply_ms" in row:
        lines.append(f"Atraso máximo do Fôlego em 60 s: {number(row.get('gui_delay_peak_ms'))} ms · "
                     f"Resposta D-Bus do KWin: {number(row.get('kwin_reply_ms'))} ms")
    monitor = row.get("monitor") or {}
    lines.append(f"Fôlego · leitura {number(row.get('collector_read_ms'))} ms · "
                 f"RSS {number(monitor.get('rss_kb'), 1024)} MiB · CPU {number(monitor.get('cpu_pct'))}%")
    if row.get("process_scan_ms") is not None or row.get("tmpfs_scan_ms") is not None:
        lines.append(f"  Processos {number(row.get('process_scan_ms'))} ms · "
                     f"temporários {number(row.get('tmpfs_scan_ms'))} ms")
    if row.get("deferred_inventories"):
        lines.append("CPU limitada · inventários adiados. Métricas e diário continuam ativos.")
    if row.get("agent_scopes_partial"):
        lines.append("Cobertura parcial dos grupos dos agentes.")
    for scope in row.get("scopes") or []:
        lines.append(f"Grupo {scope['unit']} · {number(scope['memory_bytes'], 1024**2)} MiB · "
                     f"CPU {number(scope['cpu_pct'])}% (grupo completo)")
    cap = row.get("timeline_capacity") or {}
    if cap.get("estimated_seconds_this_boot") is not None:
        lines.append(f"Histórico deste boot · {cap['estimated_seconds_this_boot'] / 3600:.1f} h "
                     "até o teto do arquivo ao ritmo recente")
    return "\n".join(lines)


def describe_summary(summary):
    def percentile(key):
        value = summary.get(key, {}).get("p95")
        return "?" if value is None else f"{value:.1f}"

    if not summary["samples"]:
        return "Sem amostras de recursos na janela."
    lines = [f"{summary['samples']} amostras · espera p95 (10 s): CPU {percentile('psi_cpu_avg10')}%, "
             f"RAM {percentile('psi_mem_avg10')}%, I/O {percentile('psi_io_avg10')}%",
             f"Coletor p95 {percentile('collector_read_ms')} ms · atraso do timer da GUI p95 "
             f"{percentile('gui_tick_delay_ms')} ms"]
    for name, stats in summary["agents"].items():
        rss = stats["rss_kb"]
        if rss["samples"]:
            lines.append(f"{name} · RSS entre {rss['min']/1024:.0f} e {rss['max']/1024:.0f} MiB "
                         f"em {rss['samples']} amostras")
    return "\n".join(lines)


def fan_text(row):
    from .deck_sensors import pd_text
    text = _fan_text(row)
    if row.get("fan_flag") is True and row.get("fan_status") == "measured":
        text += " · sinal do controlador ativo, sem calor persistente"
    if row.get("zero_hot") is True:
        text += " · calor persistente com 0 RPM, verifique a refrigeração"
    if row.get("usb_pd") is not None:
        online = row.get("external_power_online")
        if "external_power" in (row.get("source_issues") or {}):
            online = None
        text += " · " + pd_text(row["usb_pd"], online)
    return text


def _fan_text(row):
    status, rpm = row.get("fan_status"), row.get("fan_rpm")
    if status in (None, "measured") and type(rpm) is int and 0 <= rpm <= 100_000:
        return f"Cooler: {rpm} RPM"
    if status == "fault":
        return "RPM indisponível · sensor sinalizou falha"
    if status == "unbound":
        return "RPM indisponível · controlador do Deck sem driver associado"
    if status == "missing":
        return "RPM indisponível · sensor do Deck ausente no sistema"
    if status in ("unknown", "timeout", "deferred"):
        from .deck_sensors import UNAVAILABLE
        return "RPM indisponível · " + UNAVAILABLE[status]
    return "RPM indisponível"


def processor_text(row, *, include_cpu=True):
    """Shared by the live card, history and CLI. Legacy rows may lack all fields."""
    from .cpu_frequency import valid_clocks
    parts = []
    clocks = row.get("cpu_frequency_khz")
    if include_cpu and valid_clocks(clocks):
        low, high = round(min(clocks) / 1000), round(max(clocks) / 1000)
        parts.append(f"CPU {low} MHz" if low == high else f"CPU {low} a {high} MHz")
        if row.get("cpu_frequency_state") == "floor":
            parts.append("faixa mínima observada")
    if "apu" in row:
        from .apu import describe_apu
        parts.append(describe_apu(row["apu"]))
        return " · ".join(parts)
    data = row.get("desktop")
    cards = data.get("cards") if isinstance(data, dict) else None
    if not isinstance(cards, dict):
        return " · ".join(parts)
    for card in list(cards.values())[:2]:
        apu = card.get("apu") if isinstance(card, dict) else None
        if not isinstance(apu, dict):
            continue
        if apu.get("state") not in ("ok", "partial"):
            parts.append("telemetria da APU indisponível")
            continue
        if type(gpu := apu.get("gpu_mhz")) is int and 0 < gpu <= 10000:
            parts.append(f"GPU {gpu} MHz")
        if type(power := apu.get("socket_mw")) is int and 0 < power <= 60000:
            parts.append(f"APU {power/1000:.2f} W".replace(".", ","))
        if type(peak := apu.get("core_peak_c")) in (int, float) and 0 < peak <= 150:
            parts.append(f"núcleo mais quente {peak:g} °C".replace(".", ","))
        if apu.get("state") == "partial":
            parts.append("telemetria parcial da APU")
        if type(age := data.get("age_s")) in (float, int) and 0 <= age <= 3600:
            parts.append(f"leitura da APU há {age:.0f} s")
    return " · ".join(parts)


def desktop_text(row):
    data = row.get("desktop")
    if not isinstance(data, dict) and "system_read_ms" not in row:
        return processor_text(row, include_cpu=False) if "apu" in row else ""
    data = data if isinstance(data, dict) else {}
    def value(v, scale=1):
        return f"{v/scale:.1f}" if isinstance(v, (int, float)) and abs(v) < 2**60 else "?"
    states = {"unknown": "desconhecido", "partial": "parcial", "timeout": "tempo esgotado",
              "stale": "antigo", "ok": "observado"}
    parts = ["Vídeo " + states.get(data.get("state"), "desconhecido")]
    if "system_read_ms" in row:
        parts.append(f"Sistema /proc {value(row['system_read_ms'])} ms")
    if "drm_ms" in data:
        parts.append(f"DRM {value(data['drm_ms'])} ms há {value(data.get('age_s'))} s")
    if isinstance(initial := data.get("startup_ms"), dict):
        labels = {"window": "janela", "tray_begin": "início da bandeja", "tray_end": "fim da bandeja",
                  "first_paint": "primeira pintura", "first_tick": "primeiro pulso"}
        parts.extend(f"{label} em {value(initial[key])} ms" for key, label in labels.items() if key in initial)
    cards = data.get("cards")
    if isinstance(cards, dict):
        for card in list(cards.values())[:2]:
            if isinstance(card, dict):
                parts.append(f"GPU {value(card.get('busy'))}% · {value(card.get('temperature_c'))} °C · "
                             f"VRAM {value(card.get('vram'), 2**20)} MiB · GTT {value(card.get('gtt'), 2**20)} MiB")
    if apu := processor_text(row, include_cpu=False):
        parts.append(apu)
    outputs = data.get("connectors")
    if isinstance(outputs, dict):
        enabled = [key for key, v in outputs.items() if v == ["connected", "enabled"]]
        parts.append("saídas ativas " + (", ".join(enabled) or "não confirmadas"))
    if data.get("changed"):
        parts.append("mudança de saída observada")
    if data.get("gui_age_s") is not None:
        parts.append(f"pulso da interface há {value(data['gui_age_s'])} s")
    if "kwin_status" in data:
        parts.append(f"KWin {states.get(data['kwin_status'], 'desconhecido')} "
                     f"{value(data.get('kwin_ms'))} ms há {value(data.get('kwin_age_s'))} s")
    return " · ".join(parts)


def incident_video(boot):
    lines = [desktop_text(boot.get("timeline", {}).get("last") or {})]
    journal = boot.get("display_events", {})
    if journal.get("state") == "unknown":
        lines.append("Diário de vídeo indisponível")
    elif events := journal.get("events"):
        labels = {"topology": "topologia", "link": "conexão", "hang": "bloqueio",
                  "timeout": "tempo esgotado", "reset": "reinicialização", "fault": "falha"}
        lines.append(f"Último evento de vídeo na janela do kernel · {labels[events[-1]['kind']]} "
                     f"aos {events[-1]['mono_us'] / 1e6:.1f} s de boot")
    return "\n".join(line for line in lines if line)
