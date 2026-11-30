"""Prepara uma cópia do template oficial e compila o add-on no Windows."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

RAIZ = Path(os.path.abspath(Path(__file__).parent))


def executar(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def preparar(template, projeto, mdid):
    shutil.copytree(template, projeto, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(".git", "Build", "RINT"))
    for pasta in ("Src", "RINT", "interface"):
        shutil.copytree(RAIZ / pasta, projeto / pasta, dirs_exist_ok=True)
    npm = shutil.which("npm.cmd")
    if not npm:
        raise SystemExit("Instale Node.js 22+ com npm para compilar a interface.")
    ui = RAIZ / "previa"
    if not (ui / "node_modules").is_dir():
        subprocess.run([npm, "i", "--prefix", str(ui), "--ignore-scripts", "--no-audit", "--no-fund"], check=True)
    esbuild_bin = Path(r"C:\Users\vd\AppData\Local\Temp\esbuild.exe")
    if not esbuild_bin.is_file():
        origem = ui / "node_modules" / "@esbuild" / "win32-x64" / "esbuild.exe"
        if origem.is_file():
            shutil.copy2(origem, esbuild_bin)
    import os
    env = os.environ.copy()
    if esbuild_bin.is_file():
        env["ESBUILD_BINARY_PATH"] = str(esbuild_bin)
    subprocess.run(["node", str(ui / "empacotar.mjs"), str(projeto / "interface" / "previa.html")], check=True, env=env)
    (projeto / "interface" / "selecao.rc").touch()
    config = projeto / "config.json"
    dados = json.loads(config.read_text(encoding="utf-8-sig"))
    dados.update(addOnName="OPENARCHICADIMPORT", version="0.2.0", languages=["INT"],
                 defaultLanguage="INT", description="OPENARCHICADIMPORT",
                 copyright={"name": "OPENARCHICADIMPORT", "year": "%Y"})
    config.write_text(json.dumps(dados, indent=2), encoding="utf-8")
    if mdid:
        arquivo = projeto / "RFIX" / "AddOnFix.grc"
        conteudo = arquivo.read_text(encoding="utf-8-sig")
        inicio = conteudo.index("{", conteudo.index("'MDID'"))
        fim = conteudo.index("}", inicio)
        arquivo.write_text(conteudo[:inicio+1] + f"\n {mdid[0]}\n {mdid[1]}\n" +
                           conteudo[fim:], encoding="utf-8")
    with (projeto / "CMakeLists.txt").open("a", encoding="utf-8") as cmake:
        cmake.write("\n" + (RAIZ / "dependencias.cmake").read_text(encoding="utf-8"))
        # O template usa um nome fixo para o target. Incluímos a versão no
        # artefato para que APXs de SDKs diferentes não sejam confundidos.
        cmake.write("\nset_target_properties(CMakeTarget PROPERTIES "
                    "OUTPUT_NAME \"OPENARCHICADIMPORT-AC${AC_VERSION}\")\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sdk", type=Path, help="Pasta Support do Development Kit correspondente")
    p.add_argument("--versao", type=int, choices=(28, 29, 30), default=30)
    p.add_argument("--mdid", nargs=2, type=int, metavar=("DESENVOLVEDOR", "ADDON"))
    args = p.parse_args()
    sdk = Path(os.path.abspath(args.sdk))
    if not (sdk / "Inc" / "ACAPinc.h").is_file():
        p.error("Informe a pasta Support que contém Inc/ACAPinc.h")
    trabalho = RAIZ / "build"
    trabalho.mkdir(exist_ok=True)
    template = trabalho / "template"
    if not template.exists():
        executar("git", "clone", "--recurse-submodules",
                 "https://github.com/GRAPHISOFT/archicad-addon-cmake.git", template)
    executar("git", "-C", template, "submodule", "update", "--init", "--recursive")
    projeto = trabalho / f"projeto-{args.versao}"
    preparar(template, projeto, args.mdid)
    saida = trabalho / f"windows-{args.versao}"
    # O compilador de recursos do SDK inclui todos os .rc2 presentes nesta pasta.
    recursos = saida / "ResourceObjects"
    anterior = recursos / "Importador3D.gen.res.rc2"
    if anterior.exists():
        anterior.unlink()
        (recursos / "AddOnResources.stamp").unlink(missing_ok=True)
    executar("cmake", "-S", projeto, "-B", saida, "-G", "Visual Studio 17 2022",
             "-A", "x64", f"-DAC_VERSION={args.versao}", f"-DAC_API_DEVKIT_DIR={sdk}",
             "-DAC_WIN_LANGCHARSET=040904b0", "-DAC_WIN_LANGUAGEID=1033", "-DAC_WIN_CHARSETID=1200",
             f"-DLP_XML_CONVERTER_FOLDER={sdk / 'LP_XMLConverter'}")
    arquivo = saida / "Release" / f"OPENARCHICADIMPORT-AC{args.versao}.apx"
    # Não deixe um APX de uma compilação anterior parecer resultado de uma
    # compilação que falhou antes da etapa de link.
    arquivo.unlink(missing_ok=True)
    executar("cmake", "--build", saida, "--config", "Release", "--target", "CMakeTarget")
    if not arquivo.is_file():
        raise SystemExit(f"Build terminou sem produzir {arquivo}.")
    print(arquivo)


if __name__ == "__main__":
    main()
