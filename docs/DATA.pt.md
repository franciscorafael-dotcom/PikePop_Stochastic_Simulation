# Dados ambientais do Azibo

**Português** · [English](DATA.md)

`azibo_volume_data.csv` é a série de origem descarregada. O script de preparação
`scripts/prepare_azibo_data.py` converte o volume armazenado numa percentagem da
capacidade total da albufeira (54 470 dam³) e escreve as observações de março e
maio em `azibo_volume_data_clean.csv`.

## Observações de primavera em falta

A inspeção da série de origem e do ficheiro preparado encontrou estas lacunas nas
observações de março/maio no período com dados de primavera (1985–2026):

| Ano | Observação(ões) em falta | Tratamento no modelo |
|---|---|---|
| 1989 | Março e maio | Excluído da série do índice primaveril; nenhum dos meses está presente. |
| 2023 | Maio | Março mantém-se no CSV preparado, mas 2023 é excluído da série do índice primaveril porque falta o valor de maio. |

O índice primaveril de cada ano utilizável é `volume_pct de maio - volume_pct de março`,
medido em pontos percentuais. Os valores em falta não são imputados. O carregador de
dados usa apenas anos com as duas observações. O script de preparação indica os meses
em falta quando é executado, para que novas lacunas sejam detetadas.

Há 41 anos de primavera no CSV preparado, mas apenas 40 pares março/maio completos.
Os anos vão de 1985 a 2026, com 1989 totalmente ausente da série de primavera
preparada.
