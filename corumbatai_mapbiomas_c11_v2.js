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

// ===== 8. AVANÇO URBANO SOBRE O RIO =====
var APP_M = 50;          // rio de 10 a 50 m de largura; conferir na imagem (< 10 m: 30)
var HAND_VARZEA_M = 5;   // altura acima do curso d'água; critério adotado, testar 3 e 10
var TRECHO_M = 1000;     // comprimento de cada trecho avaliado

if (!TRECHO) {
  print('Defina TRECHO (e CAPTACOES) para rodar as análises do rio.');
} else {
  var dist = ee.FeatureCollection([ee.Feature(TRECHO)]).distance(2000);
  var app = dist.lte(APP_M);
  // MERIT Hydro (~90 m): base de apoio para aproximar a várzea
  var varzea = ee.Image('MERIT/Hydro/v1_0_1').select('hnd')
    .lte(HAND_VARZEA_M).and(dist.lte(BUFFER_M));

  // 8.1 Área urbana por ano em cada faixa, na APP e na várzea
  var zonas = [['0-100 m', dist.lte(100)],
               ['100-300 m', dist.gt(100).and(dist.lte(300))],
               ['300-1000 m', dist.gt(300).and(dist.lte(1000))],
               ['APP', app], ['Varzea', varzea]];
  var avanco = ee.FeatureCollection(ee.List.sequence(1985, 2025).map(function (a) {
    var u = banda(a).eq(24);
    var img = ee.Image.cat(zonas.map(function (z) {
      return ha.updateMask(u.and(z[1])).unmask(0).rename(z[0]);
    }));
    var d = img.reduceRegion({reducer: ee.Reducer.sum(), geometry: recorte,
                              scale: 30, maxPixels: 1e10});
    return ee.Feature(null, d).set('ano', a);
  }));
  var nomes = zonas.map(function (z) { return z[0]; });
  print(ui.Chart.feature.byFeature(avanco, 'ano', nomes).setOptions({
    title: 'Área urbana perto do rio (ha)', hAxis: {format: '####'}}));

  // ===== 9. PRIORIZAÇÃO (nota de 0 a 10; pesos são uma escolha, justificar) =====
  var urb = banda(2025).eq(24);
  var pressao = urb.focalMax(300, 'circle', 'meters');
  var captacao = CAPTACOES.length ?
    ee.FeatureCollection(CAPTACOES.map(function (c) {
      return ee.Feature(ee.Geometry.Point(c));
    })).distance(1000).unmask(99999).lte(1000) : ee.Image(0);
  var nota = app.unmask(0).multiply(3)
    .add(varzea.unmask(0).multiply(2))
    .add(captacao.multiply(2))
    .add(pressao.multiply(3))
    .rename('nota')
    .updateMask(banda(2025).neq(33)).clip(recorte);

  // ===== 10. ZONEAMENTO PROPOSTO =====
  // 1 Recuperação | 2 Proteção prioritária | 3 Atenção | 4 Monitoramento
  var zoneamento = ee.Image(4).where(nota.gte(4), 3).where(nota.gte(7), 2)
    .where(urb.and(app.unmask(0).or(varzea.unmask(0))), 1)
    .rename('zona').updateMask(nota.mask()).clip(recorte).toByte();
  Map.addLayer(zoneamento, {min: 1, max: 4,
    palette: ['#7b3294', '#d7191c', '#fdae61', '#1a9641']}, 'Zoneamento');

  var cortes = ee.List.sequence(TRECHO_M, TRECHO.length(), TRECHO_M);
  var partes = TRECHO.cutLines(cortes).geometries();
  var trechos = ee.FeatureCollection(
    ee.List.sequence(0, partes.size().subtract(1)).map(function (i) {
      var g = ee.Geometry(partes.get(i)).buffer(300);
      var m = nota.reduceRegion({reducer: ee.Reducer.mean(), geometry: g,
                                 scale: 30, maxPixels: 1e10}).get('nota');
      return ee.Feature(g, {trecho: ee.Number(i).add(1), nota_media: m});
    }));
  print('Trechos por prioridade', trechos.sort('nota_media', false));

  Export.table.toDrive({collection: avanco, description: 'avanco_urbano_rio',
    fileFormat: 'CSV', selectors: ['ano'].concat(nomes)});
  Export.table.toDrive({collection: trechos, description: 'prioridade_trechos',
    fileFormat: 'CSV', selectors: ['trecho', 'nota_media']});
  Export.image.toDrive({image: zoneamento, description: 'zoneamento_proposto',
    region: recorte, scale: 30, crs: 'EPSG:31983', maxPixels: 1e10});
}
