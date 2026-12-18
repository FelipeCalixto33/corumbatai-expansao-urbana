// Projeto 1 - Expansão urbana e Corumbataí, Rio Claro (SP)
// Fonte: MapBiomas Brasil, Coleção 11 (30 m, 1985-2025)

// ===== 1. PARÂMETROS (editar aqui) =====
var MARCOS = [1985, 1995, 2005, 2015, 2025];  // anos que definem os períodos
var BUFFER_M = 1000;       // faixa em torno do rio e das captações
var TRECHO = null;         // ex.: ee.Geometry.LineString([[lon,lat],[lon,lat]])
var CAPTACOES = [];        // ex.: [[lon,lat],[lon,lat]]

// Limite municipal provisório (trocar pelo do DataGEO enviado como asset)
var municipio = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.and(ee.Filter.eq('ADM1_NAME', 'Sao Paulo'),
                        ee.Filter.eq('ADM2_NAME', 'Rio Claro')))
  .geometry();

// Sem TRECHO definido, o recorte é o município inteiro
var recorte = municipio;
if (TRECHO) {
  recorte = TRECHO.buffer(BUFFER_M);
  CAPTACOES.forEach(function (c) {
    recorte = recorte.union(ee.Geometry.Point(c).buffer(BUFFER_M), 1);
  });
}

// ===== 2. DADOS =====
var lulc = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/' +
                    'mapbiomas_brazil_collection11_coverage_v3');
var ha = ee.Image.pixelArea().divide(1e4);

function banda(ano) {
  return lulc.select([ee.String('classification_').cat(ee.Number(ano).format('%d'))],
                     ['classe']);
}

function areaPorGrupo(imagem) {  // hectares por valor do pixel
  return ee.List(ha.addBands(imagem).reduceRegion({
    reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'valor'}),
    geometry: recorte, scale: 30, maxPixels: 1e10
  }).get('groups'));
}

// ===== 3. SÉRIE ANUAL DE ÁREA POR CLASSE =====
var serie = ee.FeatureCollection(ee.List.sequence(1985, 2025).map(function (a) {
  return ee.FeatureCollection(areaPorGrupo(banda(a)).map(function (g) {
    g = ee.Dictionary(g);
    return ee.Feature(null, {ano: a, classe: g.get('valor'), area_ha: g.get('sum')});
  }));
})).flatten();

print(ui.Chart.feature.byFeature(serie.filter(ee.Filter.eq('classe', 24))
    .sort('ano'), 'ano', ['area_ha'])
  .setOptions({title: 'Área urbanizada (classe 24), ha',
               hAxis: {format: '####'}, legend: {position: 'none'}}));

// ===== 4. TAXA DE CRESCIMENTO E MATRIZ DE TRANSIÇÃO =====
function urbana(ano) {
  return ee.Number(ha.updateMask(banda(ano).eq(24)).reduceRegion({
    reducer: ee.Reducer.sum(), geometry: recorte, scale: 30, maxPixels: 1e10
  }).get('area'));
}

var periodos = [];
for (var i = 0; i < MARCOS.length - 1; i++) periodos.push([MARCOS[i], MARCOS[i + 1]]);
periodos.push([MARCOS[0], MARCOS[MARCOS.length - 1]]);  // período total

var taxas = ee.FeatureCollection(periodos.map(function (p) {
  var a1 = urbana(p[0]), a2 = urbana(p[1]);
  return ee.Feature(null, {
    periodo: p[0] + '-' + p[1], inicial_ha: a1, final_ha: a2,
    taxa_anual_pct: a2.divide(a1).pow(1 / (p[1] - p[0])).subtract(1).multiply(100)
  });
}));
print('Taxa geométrica de crescimento urbano', taxas);

var transicoes = ee.FeatureCollection(periodos.map(function (p) {
  var codigo = banda(p[0]).toInt().multiply(1000).add(banda(p[1]));
  return ee.FeatureCollection(areaPorGrupo(codigo).map(function (g) {
    g = ee.Dictionary(g);
    var v = ee.Number(g.get('valor'));
    return ee.Feature(null, {periodo: p[0] + '-' + p[1],
      de: v.divide(1000).floor(), para: v.mod(1000), area_ha: g.get('sum')});
  }));
})).flatten();

// ===== 5. MAPA: ANO EM QUE CADA PIXEL APARECE COMO URBANO =====
var primeiroAno = ee.ImageCollection(ee.List.sequence(1985, 2025).map(function (a) {
  return ee.Image.constant(a).toInt().rename('ano').updateMask(banda(a).eq(24));
})).min().clip(recorte);

Map.centerObject(recorte, 12);
Map.addLayer(primeiroAno, {min: 1985, max: 2025,
  palette: ['#440154', '#3b528b', '#21918c', '#5ec962', '#fde725']},
  'Primeiro ano urbano');
Map.addLayer(ee.Image().paint(recorte, 0, 2), {palette: ['black']}, 'Recorte');

// ===== 6. PRODUTO URBANO (vegetação intraurbana) =====
var vegUrb = ee.Image('projects/mapbiomas-public/assets/brazil/urban/collection3/' +
                      'mapbiomas_brazil_collection3_urban_vegetation_v1');
print('Bandas do produto de vegetação urbana', vegUrb.bandNames());
// Conferir os códigos antes de usar (a página do MapBiomas diverge entre 1/2/3 e 24/240/241)
print('Códigos presentes (última banda)', vegUrb.select(vegUrb.bandNames().size().subtract(1))
  .reduceRegion({reducer: ee.Reducer.frequencyHistogram(), geometry: recorte,
                 scale: 30, maxPixels: 1e10}));

// ===== 7. EXPORTAÇÕES (rodar na aba Tasks) =====
Export.table.toDrive({collection: serie, description: 'serie_anual_classes',
  fileFormat: 'CSV', selectors: ['ano', 'classe', 'area_ha']});
Export.table.toDrive({collection: taxas, description: 'taxa_crescimento_urbano',
  fileFormat: 'CSV', selectors: ['periodo', 'inicial_ha', 'final_ha', 'taxa_anual_pct']});
Export.table.toDrive({collection: transicoes, description: 'matriz_transicao',
  fileFormat: 'CSV', selectors: ['periodo', 'de', 'para', 'area_ha']});
Export.image.toDrive({image: primeiroAno, description: 'primeiro_ano_urbano',
  region: recorte, scale: 30, crs: 'EPSG:31983', maxPixels: 1e10});
