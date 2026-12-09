import { histogramChart, chiSquareChart } from "./variables_charts.js";
const $ = id => document.getElementById(id);
const fmt = (value, digits = 5) => value === null ? '∞' : value.toLocaleString('es-EC', {maximumFractionDigits: digits});
const probability = value => value < 0.00001 ? value.toExponential(3) : fmt(value, 6);

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function table(headers, rows, caption) {
  const wrap = element('div', undefined, 'table-scroll');
  const node = element('table', undefined, 'metrics variables-table');
  node.append(element('caption', caption));
  const head = node.createTHead().insertRow();
  for (const label of headers) {
    const cell = element('th', label);
    cell.scope = 'col';
    head.append(cell);
  }
  const body = node.createTBody();
  for (const values of rows) {
    const row = body.insertRow();
    for (const value of values) row.insertCell().textContent = value;
  }
  wrap.append(node);
  return wrap;
}

function render(data) {
  const container = $('variables-results');
  container.replaceChildren();
  for (const dist of data.distribuciones) {
    const card = element('section', undefined, 'card variables-card');
    const heading = element('div', undefined, 'comparison-header');
    heading.append(element('h2', dist.nombre), element('strong', dist.no_rechaza ? 'No se rechaza H₀' : 'Se rechaza H₀', dist.no_rechaza ? 'test-result test-pass' : 'test-result test-reject'));
    card.append(heading, element('p', dist.parametros + ' · n = ' + fmt(data.n, 0) + ' · α = ' + fmt(data.alpha) + ' · Semilla del flujo: ' + dist.semilla),
      element('p', dist.uso, 'variables-note'), element('p', dist.formula, 'formula variables-formula'));
    card.append(table(['χ² observado', 'χ² crítico', 'gl', 'Valor p'], [[fmt(dist.chi2), fmt(dist.critico), dist.gl, probability(dist.p)]], 'Prueba chi-cuadrado de bondad de ajuste'));
    card.append(element('p', `Con α = ${fmt(data.alpha)}, p ${dist.no_rechaza ? '≥' : '<'} α. ${dist.no_rechaza ? 'La muestra es compatible con la distribución propuesta según esta prueba.' : 'Esta muestra presenta evidencia contra la distribución propuesta.'}`, 'variables-note'));
    card.append(table(['Estadístico', 'Muestra', 'Teórico'], [
      ['Media (s)', fmt(dist.media), fmt(dist.media_teorica)],
      ['Varianza (s²)', fmt(dist.varianza), fmt(dist.varianza_teorica)],
    ], 'Estadísticos de la muestra completa'));
    card.append(element('h3', 'Forma de los tiempos generados'));
    card.append(element('p', 'Azul: histograma de la muestra completa. Naranja: densidad te\u00f3rica. Los 30 intervalos tienen igual ancho y el eje horizontal muestra segundos.', 'variables-note'));
    card.append(histogramChart(dist.histograma, dist.nombre));
    card.append(element('p', 'La altura es densidad = cantidad / (n \u00d7 ancho del intervalo); el \u00e1rea total de las barras es 1. Se incluyen todos los valores de la muestra. El histograma muestra la forma; la decisi\u00f3n estad\u00edstica aparece en el gr\u00e1fico siguiente.', 'variables-note'));
    card.append(element('h3', 'Regi\u00f3n de rechazo de la prueba chi-cuadrado'));
    card.append(chiSquareChart(dist, data.alpha));
    card.append(element('p', `Zona clara: no rechazo. Zona roja: rechazo, desde el valor cr\u00edtico hacia infinito (\u00e1rea total \u03b1 = ${fmt(data.alpha)}). La l\u00ednea azul marca el \u03c7\u00b2 observado y la roja el cr\u00edtico. La cola contin\u00faa m\u00e1s all\u00e1 del borde del dibujo.`, 'variables-note'));
    card.append(element('p', `Valor p = ${probability(dist.p)}: \u00e1rea bajo la curva chi-cuadrado a la derecha del valor observado, suponiendo H\u2080 cierta. No es la probabilidad de que H\u2080 sea verdadera. No rechazar no demuestra que el modelo sea correcto.`, 'variables-note'));
    const detail = element('details');
    detail.open = false;
    detail.append(element('summary', 'Cálculo por clases'));
    detail.append(element('p', `Una clase es un intervalo que agrupa los tiempos. Para chi-cuadrado usamos ${data.k} intervalos con igual probabilidad te\u00f3rica: cada uno espera n/k = ${fmt(data.n / data.k)} valores. Sus anchos pueden variar. Son distintos de los 30 intervalos de igual ancho del histograma.`, 'variables-note'));
    detail.append(element('p', 'O es el conteo observado; E, el esperado. (O \u2212 E)\u00b2/E mide el aporte de esa clase; la suma es el \u03c7\u00b2 observado. Agrupamos porque esta prueba compara conteos. Los intervalos exactos se muestran abajo.', 'variables-note'));
    detail.append(table(['Clase', 'Intervalo (s)', 'O', 'E', '(O − E)²/E'], dist.clases.map((c, i) => [
      i + 1, `[${fmt(c.inferior)}, ${fmt(c.superior)}${i === data.k - 1 && c.superior !== null ? ']' : ')'}`,
      fmt(c.observada, 0), fmt(c.esperada), fmt(c.aporte),
    ]), 'Clases equiprobables; la última clase exponencial incluye toda la cola hasta infinito'));
    card.append(detail);
    const pairs = element('details');
    pairs.append(element('summary', 'Ver los primeros 20 pares U → X de la muestra evaluada'));
    pairs.append(table(['N.º', 'U uniforme (sin unidad)', 'X = F⁻¹(U) (s)'], dist.ejemplos.map(([i,u,x]) => [i, fmt(u, 9), fmt(x, 9)]), 'Valores antes y después de aplicar la transformada inversa'));
    card.append(pairs);
    container.append(card);
  }
}

export function initVariables() {
  const form = $('variables-form');
  const message = $('variables-status');
  form.addEventListener('input', () => {
    message.textContent = 'Hay cambios pendientes. Pulsa Generar y evaluar para recalcular.';
  });
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const data = {n:$('variables-n').valueAsNumber, k:$('variables-k').valueAsNumber,
      semilla:$('variables-seed').valueAsNumber, alpha:Number($('variables-alpha').value)};
    const controls = [...form.elements];
    controls.forEach(control => control.disabled = true);
    message.removeAttribute('data-error');
    message.textContent = 'Generando las tres muestras y calculando sus pruebas…';
    $('variables-results').replaceChildren();
    try {
      const response = await fetch('/api/variables', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)});
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'No se pudo evaluar la muestra.');
      render(result);
      message.textContent = `${fmt(result.n, 0)} valores por distribución · ${result.k} clases · Semilla base ${result.semilla} · ${result.generador}. La misma configuración reproduce los resultados.`;
    } catch (error) {
      message.textContent = error.message;
      message.setAttribute('data-error', '');
    } finally {
      controls.forEach(control => control.disabled = false);
    }
  });
}
