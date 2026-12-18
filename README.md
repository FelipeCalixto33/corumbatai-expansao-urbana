# Expansão urbana sobre o Rio Corumbataí em Rio Claro (SP), 1985–2025

Código do trabalho submetido ao Prêmio MapBiomas (9ª edição). Mede o avanço da área urbana (MapBiomas Coleção 11, classe 24) junto ao Rio Corumbataí, por trecho de cerca de 1 km, e compara dois métodos de "várzea provável" (altura sobre o canal em linha reta e HAND de drenagem do MERIT Hydro).

**Autor:** Felipe Rodrigues Calixto da Silva (UNESP, Rio Claro).

A várzea provável é altura sobre o rio e a drenagem, não área de inundação.

## Arquivos

- `corumbatai_mapbiomas_c11.js` e `corumbatai_mapbiomas_c11_v2.js`: scripts do Google Earth Engine que exportam os dados de entrada (uso do solo de 5 datas a 30 m, relevo Copernicus GLO-30, MERIT Hydro, trechos e captações).
- `common.py`: funções comuns de leitura de dados e de mapas.
- `varzea.py`: altura sobre o canal em linha reta.
- `comp.py`: comparação com o HAND do MERIT, ganho urbano por trecho e várzea no município.
- `maps2.py`: mapas.
- `requirements.txt`: bibliotecas de Python.

## Dados de entrada

Os dados de entrada não estão neste repositório. Coloque numa pasta chamada `dados`:

| Arquivo | Origem |
|---|---|
| `corumbatai_lulc_5anos_30m.tif` (5 bandas: 1985, 1995, 2005, 2015, 2025; EPSG:31983) | MapBiomas Coleção 11, exportado pelos scripts `.js` |
| `dem.tif` (30 m, EPSG:31983) | Copernicus GLO-30, exportado pelos scripts `.js` |
| `corumbatai_merit_dir_upa_hnd.tif` (dir, upa, hnd) | MERIT Hydro, exportado pelos scripts `.js` |
| `corumbatai_trechos_54.geojson` | Rio Corumbataí dividido em 54 trechos, exportado pelos scripts `.js` |
| `corumbatai_captacoes.geojson` | Posições aproximadas das captações da ETA I e da ETA II |
| limite municipal | Limite municipal público (SGB/CPRM, `LimiteMunicipal.shp`, 496,1 km², ou malha do IBGE), em GeoJSON, indicado por `MUN_GEOJSON` |

## Como rodar

```bash
pip install -r requirements.txt
export DADOS=dados
export MUN_GEOJSON=caminho/para/limite_rio_claro.geojson
python varzea.py   # altura sobre o canal em linha reta
python comp.py     # comparação com o HAND do MERIT e ganho por trecho no município
python maps2.py    # mapas
```

## Limitações

O Copernicus GLO-30 é modelo de superfície (inclui copa e edificações). A altura em linha reta ignora o caminho de drenagem. O HAND do MERIT tem 90 m. As posições das captações são aproximadas. Os trechos 1 a 3 ficam fora do município.

## Licença

Código sob licença MIT. Os dados de entrada seguem as licenças de MapBiomas, Copernicus, MERIT Hydro e IBGE.
