# Rede de alerta de cheias LoRaWAN de Joinville: simulador e análises

Material de reprodução do artigo *Edge-Decided Flood Alerts in a Municipal LoRaWAN: Official Data, Real Geometry and Discrete-Event Simulation for Joinville, Brazil*, submetido à IEEE Latin America Transactions.

> **English summary.** Reproduction material for the paper above: an open discrete-event simulator of the first phase of Joinville's municipal flood-alert LoRaWAN (25 level stations that decide their alert level on the node, 6 edge gateways, 1 central gateway), built on the official city geometry (SIMGeo, PMGRD 2026). The same JavaScript engine runs in the browser ([`simulador/index_en.html`](simulador/index_en.html), English interface, no installation) and in a Node.js batch runner (`analise/lote.js`) that produces the results of the paper's fifteen experiments (`analise/resultados_*.json`). The terrain-aware propagation chain (Longley-Rice ITM over the Copernicus GLO-30 DEM) and the figure scripts are in `analise/`. Code: MIT; derived data and results: CC BY 4.0. The remainder of this page is in Portuguese.

O simulador de eventos discretos reproduz a rede da primeira fase. Ela tem 25 estações de nível com decisão de alerta no próprio nó, 6 gateways RAK7266 de borda e 1 gateway central RAK7289CV2. A rede está montada sobre a geometria oficial de Joinville: bacias, rios e baía vêm do SIMGeo, e as estações, do PMGRD 2026. O simulador roda no navegador, sem instalação, e o mesmo código é executado em lote no Node.js para gerar os resultados do artigo.

**Simulador:** [`simulador/index.html`](simulador/index.html).

**Vista 3D:** [`simulador/index_3d.html`](simulador/index_3d.html) acrescenta uma vista tridimensional do terreno, da rede e dos uplinks, alternável com a 2D, e [`simulador/index_3d_cheia.html`](simulador/index_3d_cheia.html) soma a ela uma mancha de cheia esquemática em torno de cada estação (ilustrativa, não hidráulica — não representa área alagada). As duas páginas carregam o three.js r128 e o OrbitControls por CDN (jsDelivr) e por isso precisam de internet; o motor da simulação é o mesmo de `index.html`.

**Versão em inglês:** [`simulador/index_en.html`](simulador/index_en.html) é a tradução integral da interface de `index_3d_cheia.html` para o inglês (rótulos, tabelas, registro de eventos e números em formato en-US), feita para o artigo em inglês e para leitores internacionais. O motor de simulação é idêntico fora dos textos: com a mesma semente, produz exatamente os mesmos resultados da versão em português.

**Dispositivos por coordenadas:** [`simulador/index_coord.html`](simulador/index_coord.html) soma a tudo isso a aba **Coordenadas**, que permite posicionar por coordenadas geográficas a antena central, gateways de borda novos e estações de nível — novas ou reposicionadas. Aceita graus decimais (SIRGAS 2000) ou UTM zona 22S (EPSG:31982), com conversão ao vivo entre os dois e para o referencial local em km (origem no telhado da Prefeitura, `origem_utm` de `analise/joinville_geo.json`). As 25 estações do PMGRD permanecem intactas. Regras: posições novas ou movidas não têm entrada na tabela ITM e usam o modelo de Hata; estações novas herdam a hidrologia (bacia, atraso e amplitude) da estação existente mais próxima e ficam fora dos pares de pré-alerta; com dispositivos adicionados, os resultados deixam de ser comparáveis às tabelas do artigo (o sorteio por semente muda). A lista fica salva no navegador e pode ser exportada e importada em JSON.

## Conteúdo

| Pasta | Conteúdo |
|---|---|
| `simulador/index.html` | Simulador em HTML (JavaScript puro, sem dependências externas); carrega os dados de `dados/` por `<script src>` |
| `simulador/index_3d.html`, `index_3d_cheia.html` | Versões com vista 3D (mesmo motor; three.js r128 por CDN); a segunda inclui a mancha de cheia esquemática |
| `simulador/index_coord.html` | Versão 3D completa + aba **Coordenadas**: posicionamento da central, de gateways de borda e de estações por lat/lon (SIRGAS 2000) ou UTM 22S |
| `simulador/index_en.html` | Versão 3D completa com interface em inglês (mesmo motor e mesma semente; números em formato en-US) |
| `dados/` | Geometria, perdas ITM e séries de chuva embutidas no simulador (`jgeo.js`, `jitm.js`, `series.js`), geradas a partir dos `.json` de `analise/` |
| `analise/` | Executor em lote (`lote.js`, que lê a cópia `simulador_rede_alerta.html` da mesma pasta), propagação com relevo (`relevo_itm.py`, `cobertura_itm.py`), cobertura (`cobertura_joinville.py`), perda de entrada em edificação (`penetracao_p2109.py`), figuras (`graficos.py`, `figura_relevo.py`, `figuras_v3.py`) |
| `analise/` (dados) | Geometria de Joinville (`joinville_geo.json`), perdas ITM por enlace (`itm_joinville.json`), séries de chuva observada (`series_chuva_itapoa.json`) |
| `analise/` (resultados) | Saídas do executor em lote (`resultados_*.json`) usadas nas tabelas e figuras do artigo |
| `analise/terceiros/itmlogic/` | Implementação do modelo de Longley-Rice (ITM), licença MIT, Oughton et al. (2020) |
## Como reproduzir

**Simulador:** abra `simulador/index.html` em qualquer navegador. Cada cenário do menu corresponde a um experimento do artigo, e a mesma semente gera o mesmo resultado.

**Experimentos (Node.js 18 ou superior):**

```bash
cd analise
node lote.js 30                      # todos os experimentos, 30 réplicas
node lote.js 30 E10,E11,E12          # só os listados; grava resultados_<exp>.json
```

O E15 (`node lote.js 30 E15`) repete quatro cenários com três modelos de colisão (ALOHA, captura de 6 dB e SIR por SF de Goursaud e Gorce, padrão do módulo LoRaWAN do ns-3) e com limite de 16 ou 8 demoduladores por gateway. No simulador, os mesmos modelos estão em *Modelo de colisão* e *Demoduladores por gateway*.

**Propagação com relevo (Python 3.10 ou superior, com numpy, tifffile, imagecodecs e pyproj):**

```bash
# blocos Copernicus GLO-30 S27 W049 e W050, de https://copernicus-dem-30m.s3.amazonaws.com
set DEM_DIR=caminho\para\dem                  # Windows
python analise/relevo_itm.py                  # gera analise/itm_joinville.json
python analise/cobertura_itm.py
```

## Fontes dos dados

Ao usar os dados, cite as fontes originais:

- **Bacias, rios e baía:** Prefeitura de Joinville, SIMGeo (serviços REST públicos).
- **Estações:** Plano Municipal de Gestão de Riscos de Desastres (PMGRD 2026, Decreto n.º 72.515/2026).
- **Relevo:** Copernicus DEM GLO-30, © DLR e Airbus, fornecido pela ESA.
- **Chuva observada:** INMET, estação automática A851 (Itapoá), 2023.

## Licença

- **Código:** MIT (arquivo `LICENSE`).
- **Dados derivados e resultados (arquivos .json da pasta analise):** CC BY 4.0.
- **`terceiros/itmlogic`:** mantém a licença MIT original.

## Como citar

Use o arquivo `CITATION.cff` ou o DOI do Zenodo deste repositório.
