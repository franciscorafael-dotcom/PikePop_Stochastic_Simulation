# Dinâmica Populacional do Lúcio na Albufeira do Azibo

**Português** · [English](README.en.md)

Projeto de simulação estocástica da população de lúcio (*Esox lucius*) na Albufeira do Azibo. O modelo compara a dinâmica sem controlo com cenários de captura seletiva, perfis comportamentais e variação hidrológica baseada em dados do reservatório. O repositório também inclui uma API FastAPI e um dashboard web local (disponível em português e inglês).

**Grupo:** Francisco Veiga (al82066) · Marco Maceda (al66694)

## Estado e documentação

O código reutilizável está em `sim/`, a API em `api/`, o dashboard em `dashboard/`, os dados em `data/` e os testes existentes em `tests/`. O enunciado descreve os problemas e a metodologia; não é o relatório final da entrega. Este repositório não contém o PDF final do relatório.

- [Enunciado e especificação do modelo](docs/PROBLEM_SET.md)
- [Referências e justificação dos parâmetros](docs/azibo_referencias_e_parametros.md)
- [Notas sobre os dados ambientais](docs/DATA.pt.md)

Todos os documentos têm versão em inglês; o link está no topo de cada um.

## Requisitos

- Python 3.10 ou superior (o projeto usa anotações de tipos modernas).
- `pip` disponível na instalação de Python.
- A instalação das dependências requer acesso à Internet.

## Instalar e executar

Execute os comandos a partir da pasta raiz do projeto. A criação do ambiente virtual e a ativação variam conforme o terminal.

### Windows PowerShell

```powershell
py -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

Se a política de execução impedir a ativação do ambiente, permita scripts apenas nesta sessão e volte a ativar:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& .\.venv\Scripts\Activate.ps1
```

### Windows Command Prompt (CMD)

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

### Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

Em Debian/Ubuntu, se `venv` não estiver instalado, instale o pacote `python3-venv` através do gestor de pacotes da distribuição e repita os comandos.

### macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

Com o servidor em execução, abra [http://127.0.0.1:8000](http://127.0.0.1:8000) para usar o dashboard; o botão **PT/EN** no topo alterna o idioma. A documentação interativa da API está em [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Para parar o servidor, use `Ctrl+C` no terminal. Para sair do ambiente virtual, execute `deactivate`.

## Dados ambientais

O dashboard e o endpoint ambiental usam `data/azibo_volume_data_clean.csv`, preparado a partir do ficheiro de origem `data/azibo_volume_data.csv`. O modelo calcula, para cada ano com ambos os registos, a diferença entre o volume percentual de maio e o de março; anos incompletos são excluídos. As instruções e lacunas conhecidas estão em [docs/DATA.pt.md](docs/DATA.pt.md).

Para voltar a preparar o CSV limpo, com o ambiente virtual ativo, execute na raiz:

```bash
python scripts/prepare_azibo_data.py
```

O comando é igual nos quatro terminais depois de ativar o ambiente virtual. O script requer as dependências listadas em `requirements.txt`.

## Testes

Para executar a suite existente, na raiz do projeto e com o ambiente virtual ativo:

```bash
python -m pytest
```

## Estrutura do projeto

| Caminho | Conteúdo |
|---|---|
| `sim/` | Classes do modelo, simulações, estatística e transformação ambiental |
| `api/` | Aplicação FastAPI, rotas e schemas de validação |
| `dashboard/` | Interface web servida pela própria API (PT/EN) |
| `data/` | Série original e CSV de volume limpo |
| `scripts/` | Preparação dos dados ambientais |
| `tests/` | Testes unitários e de simulação |
| `plots/` | Funções auxiliares de gráficos |
| `docs/` | Enunciado, referências e notas dos dados (PT e EN) |

## Limites e resultados

`max_pop` é uma escala do modelo, não um censo de lúcios. Não há no projeto uma série pública de abundância do Azibo para validar diretamente a população simulada. Os resultados são explorações do modelo e dependem dos pressupostos descritos no enunciado. Os valores de referência publicados na secção de testes estatísticos do enunciado foram calculados com uma série ambiental sintética; não devem ser apresentados como resultados recalculados com a série real sem executar essa análise.
