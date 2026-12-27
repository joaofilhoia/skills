"""Grava o prompt de limpeza no Handy e deixa o Groq selecionado.

Uso: python aplicar_prompt.py prompt.txt [--voz nano|grande] [--modelo ID]
     python aplicar_prompt.py --desfazer [--mesmo-assim]
     Nos dois: [--config ARQUIVO] [--handy-fechado]
Com --voz, também baixa o modelo de voz, confere o arquivo e pula a tela inicial.
Com --desfazer, volta só o que o kit mudou. O que você mudou depois fica, com aviso.
Não pede nem mostra chave de API. Faz cópia do arquivo antes de mudar.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

ID = "kit_ditado"
NOME = "Limpeza do ditado"

# Endereço, tamanho e sha256 copiados do catálogo do Handy 0.10.3.
SITE = "https://huggingface.co/handy-computer"
VOZES = {
    "nano": ("cohere-transcribe-2.0-nano", "e964315c3683c5c767418452ccce0819f455ac11", 527797280,
             "2afb16bce03e75f2c25aefc3dbc0eaba8734a98a6ddb3bba50147d6b6fcbcd89"),
    "grande": ("cohere-transcribe-2.0", "c5ee570b152bafdede71a08da15a10526d889209", 2352361856,
               "5541edf296d1c2eac72aa299d653ad750dc1161c8986e1a3df560c3f1507d9ca"),
}


def achar_config():
    casa = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", casa / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = casa / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", casa / ".local" / "share"))
    return base / "com.pais.handy" / "settings_store.json"


def handy_aberto():
    """True, False ou None quando não dá para saber."""
    try:
        if sys.platform == "win32":
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq handy.exe"],
                               capture_output=True, text=True, errors="replace")
            return "handy.exe" in r.stdout.lower() if r.returncode == 0 else None
        r = subprocess.run(["pgrep", "-ix", "handy"], capture_output=True)
        return {0: True, 1: False}.get(r.returncode)
    except OSError:
        return None


# O que o kit muda na configuração. Tudo o mais, inclusive a chave, fica como está.
CAMPOS = {
    "prompt": "prompt do kit",
    "modelo_groq": "modelo de limpeza do Groq",
    "post_process_selected_prompt_id": "prompt selecionado",
    "post_process_enabled": "Pós-Processamento ligado ou desligado",
    "post_process_provider_id": "provedor de limpeza",
    "selected_model": "modelo de voz",
    "onboarding_completed": "tela inicial",
}


def ler(cfg):
    """Valor de cada campo: [] se não existe, [valor] se existe."""
    do_kit = [{"name": x.get("name"), "prompt": x.get("prompt")}
              for x in cfg.get("post_process_prompts") or [] if x.get("id") == ID]
    modelos = cfg.get("post_process_models") or {}
    valores = {"prompt": do_kit[:1], "modelo_groq": [modelos["groq"]] if "groq" in modelos else []}
    for campo in CAMPOS:
        if campo not in valores:
            valores[campo] = [cfg[campo]] if campo in cfg else []
    return valores


def por(cfg, campo, valor):
    """Grava um campo no mesmo formato de ler()."""
    if campo == "prompt":
        prompts = [x for x in cfg.get("post_process_prompts") or [] if x.get("id") != ID]
        cfg["post_process_prompts"] = prompts + [{"id": ID, **v} for v in valor]
        return
    if campo == "modelo_groq":
        cfg["post_process_models"] = cfg.get("post_process_models") or {}
        cfg, campo = cfg["post_process_models"], "groq"
    if valor:
        cfg[campo] = valor[0]
    else:
        cfg.pop(campo, None)


def gravar(arq, dados):
    novo = arq.with_name(arq.name + ".novo")
    if arq.exists():
        shutil.copy2(arq, novo)
    novo.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    json.loads(novo.read_text(encoding="utf-8"))
    os.replace(novo, arq)


def copiar(arq, motivo):
    base = f"{arq.stem}.antes-{motivo}-{time.strftime('%Y%m%d-%H%M%S')}"
    copia, n = arq.with_name(base + ".json"), 1
    while copia.exists():
        n += 1
        copia = arq.with_name(f"{base}-{n}.json")
    shutil.copy2(arq, copia)
    return copia


def ler_registro(reg):
    """Lê o registro do que o kit mudou. Ele não guarda chave."""
    if not reg.is_file():
        return {}
    try:
        campos = json.loads(reg.read_text(encoding="utf-8"))["campos"]
        return {c: {"antes": list(campos[c]["antes"]), "depois": list(campos[c]["depois"])}
                for c in campos if c in CAMPOS}
    except (ValueError, KeyError, TypeError):
        sys.exit(f"ERRO: o registro {reg.name} está estragado. Nada foi alterado.")


def desfazer(arq, dados, reg, mesmo_assim):
    cfg, registro = dados["settings"], ler_registro(reg)
    copias = sorted(arq.parent.glob(f"{arq.stem}.antes-*.json"))
    if not registro:
        dica = f" Há {len(copias)} cópia(s) na pasta; a mais antiga é {copias[0].name}." if copias else ""
        sys.exit(f"ERRO: não achei registro do kit em {arq.parent}. Nada foi alterado.{dica}")

    atual, voltar, ficou = ler(cfg), [], {}
    for campo, v in registro.items():
        if atual[campo] == v["antes"]:
            continue
        if atual[campo] == v["depois"] or mesmo_assim:
            voltar.append(campo)
        else:
            ficou[campo] = v

    avisos = []
    if voltar:
        copias.append(copiar(arq, "de-desfazer"))
        for campo in voltar:
            por(cfg, campo, registro[campo]["antes"])
        escolhido = cfg.get("post_process_selected_prompt_id")
        if escolhido and escolhido not in [x.get("id") for x in cfg.get("post_process_prompts") or []]:
            cfg["post_process_selected_prompt_id"] = None
            avisos.append("O prompt que estava selecionado não existe mais. Escolha outro em Pós-Processamento.")
        gravar(arq, dados)
    if ficou:
        gravar(reg, {"campos": ficou})
    else:
        reg.unlink()

    print("Voltou ao que era antes do kit:" if voltar else "Não havia nada para voltar.")
    for campo in voltar:
        print("  -", CAMPOS[campo])
    if ficou:
        print("Ficou como está, porque foi mudado depois do kit:")
        for campo in ficou:
            print("  -", CAMPOS[campo])
        print("Para voltar isso também, rode com --desfazer --mesmo-assim.")
    for aviso in avisos:
        print(aviso)
    if "selected_model" in voltar:
        print("O arquivo do modelo de voz continua no disco. Se não quiser mais, apague em Modelos, no Handy.")
    print("A chave do Groq não foi mexida. Para tirar, apague no Handy e em console.groq.com/keys.")
    if copias:
        print(f"Há {len(copias)} cópia(s) da configuração, que podem conter a chave. Abra o Handy, confira "
              f"e apague os arquivos {arq.stem}.antes-*.json em {arq.parent}")


def baixar_voz(nome, pasta):
    """Deixa o modelo na pasta do Handy e devolve o id. Só aceita o arquivo do catálogo."""
    voz, revisao, tamanho, sha = VOZES[nome]
    destino = pasta / f"{voz}-Q8_0.gguf"
    if destino.is_file() and destino.stat().st_size == tamanho:
        print("Modelo de voz já estava baixado.")
        return voz
    pasta.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(pasta).free < tamanho + 500_000_000:
        sys.exit("ERRO: falta espaço em disco para o modelo de voz. Nada foi alterado.")
    parcial = pasta / f"{destino.name}.kit"
    conta, feito, aviso = hashlib.sha256(), 0, 0
    print(f"Baixando {voz} ({tamanho / 2**20:.0f} MB)...", flush=True)
    try:
        url = f"{SITE}/{voz}-gguf/resolve/{revisao}/{destino.name}"
        with urllib.request.urlopen(url, timeout=60) as r, open(parcial, "wb") as f:
            while bloco := r.read(1 << 20):
                f.write(bloco)
                conta.update(bloco)
                feito += len(bloco)
                if feito * 10 // tamanho > aviso:
                    aviso = feito * 10 // tamanho
                    print(f"  {aviso * 10}%", flush=True)
        if feito != tamanho or conta.hexdigest() != sha:
            sys.exit("ERRO: o modelo de voz veio diferente do catálogo do Handy e foi descartado. "
                     "Nada foi alterado.")
        os.replace(parcial, destino)
    except OSError as e:
        sys.exit(f"ERRO: não consegui baixar o modelo de voz ({e}). Baixe pela tela Modelos do Handy "
                 "e rode sem --voz. Nada foi alterado.")
    finally:
        parcial.unlink(missing_ok=True)
    return voz


def main():
    p = argparse.ArgumentParser()
    p.add_argument("prompt", type=Path, nargs="?")
    p.add_argument("--modelo", default="qwen/qwen3.8-27b")
    p.add_argument("--voz", choices=sorted(VOZES), help="baixa e seleciona o modelo de voz")
    p.add_argument("--desfazer", action="store_true", help="volta o que o kit mudou")
    p.add_argument("--mesmo-assim", action="store_true",
                   help="com --desfazer, volta também o que você mudou depois")
    p.add_argument("--config", type=Path)
    p.add_argument("--handy-fechado", action="store_true",
                   help="use só se você conferiu que o Handy está fechado")
    a = p.parse_args()

    if a.desfazer == bool(a.prompt):
        p.error("passe o arquivo do prompt ou --desfazer, um dos dois")
    if not a.desfazer:
        texto = a.prompt.read_text(encoding="utf-8-sig").strip()
        if "${output}" not in texto:
            sys.exit("ERRO: o prompt precisa ter ${output}. Nada foi alterado.")
        sobrou = re.findall(r"\{\{\w+\}\}", texto)
        if sobrou:
            sys.exit(f"ERRO: falta preencher {', '.join(sobrou)}. Nada foi alterado.")

    if not a.handy_fechado:
        aberto = handy_aberto()
        if aberto:
            sys.exit("ERRO: o Handy está aberto. Saia dele pelo ícone perto do relógio e rode de novo.")
        if aberto is None:
            sys.exit("ERRO: não consegui ver se o Handy está aberto. Confira e rode com --handy-fechado.")

    arq = a.config or achar_config()
    if not arq.is_file():
        sys.exit(f"ERRO: não achei {arq}. Abra o Handy uma vez, feche e rode de novo.")
    try:
        dados = json.loads(arq.read_text(encoding="utf-8-sig"))
        cfg = dados["settings"]
        assert isinstance(cfg, dict)
    except (ValueError, KeyError, TypeError, AssertionError):
        sys.exit("ERRO: o arquivo do Handy não está no formato esperado. Nada foi alterado.")

    reg = arq.with_name("kit_ditado_registro.json")
    if a.desfazer:
        return desfazer(arq, dados, reg, a.mesmo_assim)

    velho, antes = ler_registro(reg), ler(cfg)
    voz = baixar_voz(a.voz, arq.parent / "models") if a.voz else None
    copia = copiar(arq, "do-kit")

    por(cfg, "prompt", [{"name": NOME, "prompt": texto}])
    por(cfg, "modelo_groq", [a.modelo])
    cfg["post_process_selected_prompt_id"] = ID
    cfg["post_process_enabled"] = True
    cfg["post_process_provider_id"] = "groq"
    if voz:
        cfg["selected_model"] = voz
        cfg["onboarding_completed"] = True

    # Rodando de novo, o "antes" continua sendo o de antes da primeira vez,
    # a não ser que a pessoa tenha mudado o campo entre uma vez e outra.
    campos = {}
    for campo, depois in ler(cfg).items():
        v = velho.get(campo)
        original = v["antes"] if v and v["depois"] == antes[campo] else antes[campo]
        if original != depois:
            campos[campo] = {"antes": original, "depois": depois}
    gravar(reg, {"campos": campos})
    gravar(arq, dados)

    atalho = ((cfg.get("bindings") or {}).get("transcribe_with_post_process") or {}).get("current_binding")
    print("Pronto. Prompt gravado e Groq selecionado.")
    print("Modelo de limpeza:", a.modelo)
    print("Modelo de voz:", cfg.get("selected_model") or "falta escolher no Handy, em Modelos")
    print("Atalho com limpeza:", atalho or "veja em Geral, no Handy")
    print("Cópia de antes:", copia)
    print("Para voltar atrás: feche o Handy e rode este script com --desfazer")
    print("Falta colar a chave do Groq no Handy, em Pós-Processamento.")


if __name__ == "__main__":
    main()
