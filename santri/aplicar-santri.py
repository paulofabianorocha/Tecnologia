#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Aplica a identidade Santri Tecnologia num clone/fork do rustdesk/rustdesk.

Uso (na raiz do fork, com submódulos inicializados):
    python santri/aplicar-santri.py            # aplica o patch
    python santri/aplicar-santri.py --check    # só confere, não altera

O script é idempotente: rodar duas vezes não quebra nada.
Ele NÃO remove avisos de licença/créditos do RustDesk (AGPL-3.0).

=====================================================================
PONTO ÚNICO DE CONFIGURAÇÃO — troque aqui quando sair do IP interno
para o IP público / domínio da Santri (ou use a variável de ambiente
SANTRI_SERVER_HOST, que tem prioridade sobre o valor abaixo):
=====================================================================
"""
import os
import re
import shutil
import sys
from pathlib import Path

CONFIG = {
    # Servidor ID/Relay padrão embutido no app.
    # Hoje: IP interno da VM (teste na rede local).
    # Depois: IP público fixo ou domínio/DDNS, ex.: "remoto.santritecnologia.com.br"
    "server_host": os.environ.get("SANTRI_SERVER_HOST", "192.168.3.47"),
    # Chave PÚBLICA do servidor hbbs (data/id_ed25519.pub). Pode embutir.
    # A chave privada nunca sai do servidor.
    "server_public_key": os.environ.get(
        "SANTRI_SERVER_KEY", "ff7afnGHylrpg4mOWyL9rmvo5avd8JcDqZYI8S4Jm8k="
    ),
    "app_display_name": "Santri Tecnologia",   # nome que o cliente vê
    "app_internal_name": "SantriTecnologia",   # serviço/pasta/URI (sem espaço)
    "accent": "0xFF0277C8",                    # azul Santri (tema da plataforma)
    "accent50": "0x770277C8",
    "accent80": "0xAA0277C8",
}

ROOT = Path.cwd()
SCRIPT_DIR = Path(__file__).resolve().parent
CHECK_ONLY = "--check" in sys.argv
problems = []
applied = []


def patch_file(relpath, replacements):
    """replacements: lista de (regex, substituto, descrição)."""
    path = ROOT / relpath
    if not path.exists():
        problems.append(f"arquivo não encontrado: {relpath}")
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    original = text
    for pattern, repl, desc in replacements:
        new_text, n = re.subn(pattern, repl, text, count=1)
        if n == 0:
            # Já aplicado numa rodada anterior?
            if repl.replace("\\", "") in text or desc.endswith("(já aplicado ok)"):
                applied.append(f"{relpath}: {desc} (já estava aplicado)")
                continue
            problems.append(f"{relpath}: padrão não encontrado -> {desc}")
            continue
        text = new_text
        applied.append(f"{relpath}: {desc}")
    if text != original and not CHECK_ONLY:
        path.write_text(text, encoding="utf-8")


def main():
    host = CONFIG["server_host"].strip()
    key = CONFIG["server_public_key"].strip()
    if not host or not key:
        sys.exit("ERRO: server_host/server_public_key vazios na CONFIG.")

    # 1) Servidor padrão, chave pública e nome interno do app.
    #    Fica no submódulo libs/hbb_common — por isso o patch roda depois
    #    do `git submodule update --init` (local) / checkout com submódulos (CI).
    patch_file("libs/hbb_common/src/config.rs", [
        (r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[.*?\];',
         f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{host}"];',
         f"servidor ID/Relay padrão = {host}"),
        (r'pub const RS_PUB_KEY: &str = ".*?";',
         f'pub const RS_PUB_KEY: &str = "{key}";',
         "chave pública do servidor embutida"),
        (r'APP_NAME: RwLock<String> = RwLock::new\(".*?"\.to_owned\(\)\)',
         f'APP_NAME: RwLock<String> = RwLock::new("{CONFIG["app_internal_name"]}".to_owned())',
         f"nome interno do app = {CONFIG['app_internal_name']}"),
    ])

    # 2) Título na barra da janela (Flutter desktop).
    patch_file("flutter/lib/desktop/widgets/tabbar_widget.dart", [
        (r'"RustDesk",', f'"{CONFIG["app_display_name"]}",',
         "título da janela = Santri Tecnologia"),
    ])

    # 3) Cor de destaque azul Santri no tema Flutter.
    patch_file("flutter/lib/common.dart", [
        (r"static const Color accent = Color\(0x[0-9A-Fa-f]{8}\);",
         f"static const Color accent = Color({CONFIG['accent']});",
         "cor accent azul Santri"),
        (r"static const Color accent50 = Color\(0x[0-9A-Fa-f]{8}\);",
         f"static const Color accent50 = Color({CONFIG['accent50']});",
         "cor accent50 azul Santri"),
        (r"static const Color accent80 = Color\(0x[0-9A-Fa-f]{8}\);",
         f"static const Color accent80 = Color({CONFIG['accent80']});",
         "cor accent80 azul Santri"),
    ])

    # 4) Metadados do executável Windows (propriedades do arquivo).
    #    LegalCopyright original é MANTIDO de propósito (crédito/AGPL).
    patch_file("flutter/windows/runner/Runner.rc", [
        (r'VALUE "CompanyName", ".*?"',
         f'VALUE "CompanyName", "{CONFIG["app_display_name"]}"',
         "CompanyName = Santri Tecnologia"),
        (r'VALUE "FileDescription", ".*?"',
         f'VALUE "FileDescription", "{CONFIG["app_display_name"]} - Acesso Remoto"',
         "FileDescription = Santri Tecnologia - Acesso Remoto"),
        (r'VALUE "ProductName", ".*?"',
         f'VALUE "ProductName", "{CONFIG["app_display_name"]}"',
         "ProductName = Santri Tecnologia"),
    ])

    # 5) Ícones gerados da logo Santri (assets/icons espelha os caminhos do repo).
    icons_src = SCRIPT_DIR / "assets" / "icons"
    if not icons_src.exists():
        problems.append(f"pasta de ícones não encontrada: {icons_src}")
    else:
        for src in sorted(icons_src.rglob("*")):
            if src.is_file():
                rel = src.relative_to(icons_src)
                dst = ROOT / rel
                if not dst.parent.exists():
                    problems.append(f"destino de ícone inexistente: {rel}")
                    continue
                if not CHECK_ONLY:
                    shutil.copyfile(src, dst)
                applied.append(f"ícone: {rel}")

    print("=== Patch Santri Tecnologia ===")
    print(f"Servidor padrão : {host} (ID/Relay, portas 21115-21117)")
    print(f"Chave pública   : {key}")
    for line in applied:
        print("  OK  ", line)
    if problems:
        print("\nPROBLEMAS (o upstream pode ter mudado; revise antes de compilar):")
        for line in problems:
            print("  !!  ", line)
        sys.exit(1)
    print("\nPatch aplicado com sucesso." if not CHECK_ONLY
          else "\nConferência OK (nenhum arquivo alterado).")


if __name__ == "__main__":
    main()
