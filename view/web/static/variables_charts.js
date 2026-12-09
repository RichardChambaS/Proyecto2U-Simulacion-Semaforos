const ns = 'http://www.w3.org/2000/svg';
const fmt = value => value.toLocaleString('es-EC', {maximumFractionDigits: 3});

function plot(range, maxY, xLabel, yLabel, description) {
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 800 310');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', description);
  svg.classList.add('frequency-chart');
  function shape(tag, attrs, text) {
    const node = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    if (text !== undefined) node.textContent = text;
    svg.append(node);
    return node;
  }
  const x = value => 65 + (value - range[0]) / (range[1] - range[0]) * 710;
  const y = value => 255 - value / maxY * 200;
  for (let i = 0; i <= 4; i++) {
    const value = maxY * i / 4;
    shape('line', {x1:65, x2:775, y1:y(value), y2:y(value), stroke:'#dce3ed'});
    shape('text', {x:58, y:y(value)+4, 'text-anchor':'end', fill:'#52647a', 'font-size':12}, fmt(value));
  }
  for (let i = 0; i <= 5; i++) {
    const value = range[0] + (range[1] - range[0]) * i / 5;
    shape('text', {x:x(value), y:275, 'text-anchor':'middle', fill:'#52647a', 'font-size':12}, fmt(value));
  }
  shape('text', {x:65, y:17, fill:'#344a63', 'font-size':13}, yLabel);
  shape('text', {x:420, y:302, 'text-anchor':'middle', fill:'#344a63', 'font-size':13}, xLabel);
  const path = points => points.map(([a,b], i) => `${i ? 'L' : 'M'}${x(a)},${y(b)}`).join(' ');
  return {svg, shape, x, y, path};
}

export function histogramChart(hist, name) {
  const {bordes, conteos, densidades, curva} = hist;
  const maxY = Math.max(...densidades, ...curva.map(p => p[1])) * 1.18;
  const p = plot([bordes[0], bordes.at(-1)], maxY, 'Tiempo generado X (segundos)', 'Densidad (1/s)',
    `Histograma de ${name}: 30 intervalos de igual ancho, datos generados en azul y densidad te\u00f3rica en naranja.`);
  densidades.forEach((value, i) => {
    const bar = p.shape('rect', {x:p.x(bordes[i]), y:p.y(value), width:p.x(bordes[i+1])-p.x(bordes[i]),
      height:p.y(0)-p.y(value), fill:'#174bd3', 'fill-opacity':.65, stroke:'#ffffff', 'stroke-width':.6});
    const title = document.createElementNS(ns, 'title');
    title.textContent = `${fmt(bordes[i])} a ${fmt(bordes[i+1])} s: ${conteos[i]} valores; densidad ${fmt(value)}`;
    bar.append(title);
  });
  p.shape('path', {d:p.path(curva), fill:'none', stroke:'#a44816', 'stroke-width':2.8});
  return p.svg;
}

export function chiSquareChart(dist, alpha) {
  const points = dist.prueba_grafico.curva;
  const p = plot([0, points.at(-1)[0]], Math.max(...points.map(v=>v[1])) * 1.25,
    'Estad\u00edstico \u03c7\u00b2 (sin unidad)', 'Densidad de chi-cuadrado bajo H\u2080',
    `Prueba chi-cuadrado, ${dist.gl} grados de libertad. Rechazo a la derecha de ${fmt(dist.critico)}; observado ${fmt(dist.chi2)}. ${dist.no_rechaza ? 'No se rechaza' : 'Se rechaza'} H0.`);
  function area(values, color) {
    p.shape('path', {d:p.path([[values[0][0],0], ...values, [values.at(-1)[0],0]])+' Z', fill:color, 'fill-opacity':.35});
  }
  area(points.filter(([x])=>x <= dist.critico), '#bcdde5');
  area(points.filter(([x])=>x >= dist.critico), '#e77272');
  p.shape('path', {d:p.path(points), fill:'none', stroke:'#36445b', 'stroke-width':2.5});
  for (const [value, color] of [[dist.critico,'#b42318'],[dist.chi2,'#174bd3']]) {
    p.shape('line', {x1:p.x(value), x2:p.x(value), y1:55, y2:255, stroke:color, 'stroke-width':2.4, 'stroke-dasharray':'6 4'});
  }
  p.shape('text', {x:65, y:39, fill:'#174bd3', 'font-size':12}, `Observado = ${fmt(dist.chi2)}`);
  p.shape('text', {x:340, y:39, fill:'#b42318', 'font-size':12}, `Cr\u00edtico = ${fmt(dist.critico)}; cola de rechazo \u03b1 = ${fmt(alpha)}`);
  return p.svg;
}
