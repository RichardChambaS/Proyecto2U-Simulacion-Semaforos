export const colors = { via1: "#2862db", via2: "#007c7c", a: "#bd591f", b: "#2862db" };

const stages = new WeakMap();
const carLength = 38;
const spacing = 46;
const firstInQueue = 38;
const approachSeconds = 6;
const directExitSeconds = .76;
const headStartSeconds = .48;
const queueExitSeconds = 1.4;
const advanceDelaySeconds = .12;
const advanceSeconds = .72;

export function lastEvent(events, time) {
  let low = 0;
  let high = events.length;
  while (low < high) {
    const middle = Math.floor((low + high) / 2);
    if (events[middle][0] <= time) low = middle + 1;
    else high = middle;
  }
  return low - 1;
}

function surface(canvas) {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  if (!width || !height) return null;
  const density = window.devicePixelRatio || 1;
  const w = Math.round(width * density);
  const h = Math.round(height * density);
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(w / width, 0, 0, h / height, 0, 0);
  ctx.clearRect(0, 0, width, height);
  return { ctx, width, height };
}

function rectangle(ctx, x, y, w, h, radius, color) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, radius);
  ctx.fillStyle = color;
  ctx.fill();
}

function stroke(ctx, color, width, points, dash = []) {
  ctx.beginPath();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.setLineDash(dash);
  points.forEach(([x, y], index) => {
    if (index === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();
  ctx.setLineDash([]);
}

function signal(ctx, x, y, isGreen) {
  rectangle(ctx, x - 12, y - 22, 24, 44, 5, "#111d2e");
  ctx.strokeStyle = "#69809c";
  ctx.lineWidth = 1.4;
  ctx.stroke();
  const lamps = [isGreen ? "#50363e" : "#ff7782", isGreen ? "#65e4af" : "#344c4d"];
  lamps.forEach((color, index) => {
    ctx.beginPath();
    ctx.arc(x, y - 9 + 18 * index, 5.5, 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();
  });
}

function car(ctx, lane, distance, opacity = 1) {
  ctx.save();
  ctx.globalAlpha = opacity;
  ctx.translate(lane.x + lane.backX * distance, lane.y + lane.backY * distance);
  ctx.rotate(lane.rotation);
  rectangle(ctx, -carLength / 2, -12, carLength, 24, 5, lane.color);
  rectangle(ctx, 3, -8, 9, 16, 2, "#192a43");
  rectangle(ctx, -12, -8, 6, 16, 2, "#192a43");
  ctx.fillStyle = "#e9f7ff";
  ctx.fillRect(16, -8, 2, 3);
  ctx.fillRect(16, 5, 2, 3);
  ctx.restore();
}

function laneLabel(ctx, text, x, y, color) {
  ctx.font = "700 21px system-ui";
  const width = ctx.measureText(text).width + 30;
  rectangle(ctx, x, y, width, 37, 7, "#17283e");
  ctx.strokeStyle = "#526888";
  ctx.lineWidth = 1;
  ctx.stroke();
  ctx.fillStyle = color;
  ctx.fillText(text, x + 15, y + 25);
}

function stageLayout(canvas, width, height) {
  const cached = stages.get(canvas);
  if (cached?.width === width && cached.height === height &&
      cached.backdrop.width === canvas.width && cached.backdrop.height === canvas.height) {
    return cached;
  }
  const scale = Math.min(width / 760, height / 410);
  const w = width / scale;
  const h = height / scale;
  const x = w * .50;
  const y = h * .32;
  const road = 46;
  const backdrop = document.createElement("canvas");
  backdrop.width = canvas.width;
  backdrop.height = canvas.height;
  const ctx = backdrop.getContext("2d");
  ctx.setTransform(backdrop.width / w, 0, 0, backdrop.height / h, 0, 0);
  ctx.fillStyle = "#192c43";
  ctx.fillRect(0, 0, w, h);
  for (let line = 12; line < w; line += 28) {
    stroke(ctx, "#263c55", 1, [[line, 0], [line, h]]);
  }
  for (let line = 12; line < h; line += 28) {
    stroke(ctx, "#263c55", 1, [[0, line], [w, line]]);
  }

  ctx.fillStyle = "#56657a";
  ctx.fillRect(0, y - road - 4, w, 2 * (road + 4));
  ctx.fillRect(x - road - 4, 0, 2 * (road + 4), h);
  ctx.fillStyle = "#29384e";
  ctx.fillRect(0, y - road, w, 2 * road);
  ctx.fillRect(x - road, 0, 2 * road, h);
  stroke(ctx, "#78889f", 1.3, [[0, y + 28], [x - road - 12, y + 28]], [12, 12]);
  stroke(ctx, "#78889f", 1.3, [[x + road + 12, y + 28], [w, y + 28]], [12, 12]);
  stroke(ctx, "#78889f", 1.3, [[x - 28, h], [x - 28, y + road + 12]], [12, 12]);
  stroke(ctx, "#78889f", 1.3, [[x - 28, y - road - 12], [x - 28, 0]], [12, 12]);
  stroke(ctx, "#e8eef7", 4, [[x - road - 8, y - 29], [x - road - 8, y + 22]]);
  stroke(ctx, "#e8eef7", 4, [[x - 21, y + road + 8], [x + 31, y + road + 8]]);
  stroke(ctx, "#a1b2c9", 2.5, [[x + road + 44, y], [x + road + 67, y], [x + road + 60, y - 7]]);
  stroke(ctx, "#a1b2c9", 2.5, [[x + 3, y - road - 29], [x + 3, y - road - 52], [x + 10, y - road - 45]]);

  const lanes = [
    { x: x - road + 5, y: y - 3, backX: -1, backY: 0, rotation: 0, color: "#80abff" },
    { x: x + 4, y: y + road - 5, backX: 0, backY: 1, rotation: -Math.PI / 2, color: "#68ddd5" },
  ];
  lanes[0].entry = lanes[0].x;
  lanes[0].exit = w - lanes[0].x;
  lanes[1].entry = h - lanes[1].y;
  lanes[1].exit = lanes[1].y;
  laneLabel(ctx, "VÍA 1", 17, y + road + 14, lanes[0].color);
  laneLabel(ctx, "VÍA 2", x + road + 22, y + road + 64, lanes[1].color);

  // Both approaches reserve room for incoming cars and display the same number of queued cars.
  const queueLimit = 1 + Math.floor((Math.min(lanes[0].entry, lanes[1].entry) - firstInQueue - 58) / spacing);
  const layout = { backdrop, width, height, scale, x, y, road, lanes, queueLimit };
  stages.set(canvas, layout);
  return layout;
}

export function indexArrivals(events) {
  const arrivals = [[], []];
  for (const event of events) {
    if (event[1] === "llegada" || event[1] === "paso") arrivals[event[2] - 1].push(event);
  }
  return arrivals;
}

function advanceProgress(elapsed) {
  return Math.min(1, Math.max(0, (elapsed - advanceDelaySeconds) / advanceSeconds));
}

function drawApproach(ctx, lane, laneIndex, arrivals, time, queue, queueLimit, departure) {
  const elapsed = departure ? time - departure[0] : Infinity;
  const advance = advanceProgress(elapsed);
  const offset = (1 - advance) * spacing;
  const revealTail = departure && departure[4 + laneIndex] >= queueLimit;
  for (let index = 0; index < Math.min(queue, queueLimit); index++) {
    const opacity = revealTail && index === queueLimit - 1 ? advance : 1;
    car(ctx, lane, firstInQueue + index * spacing + offset, opacity);
  }

  const outside = lane.entry + carLength / 2;
  let minimum = queue > 0 ? firstInQueue + Math.min(queue, queueLimit) * spacing + offset : 0;
  const first = lastEvent(arrivals, time) + 1;
  for (let index = first; index < arrivals.length; index++) {
    const event = arrivals[index];
    const eta = event[0] - time;
    if (eta >= approachSeconds || minimum >= outside) break;
    const direct = event[1] === "paso";
    const slot = event[4 + laneIndex] - 1;
    const slotOffset = (1 - advanceProgress(elapsed + eta)) * spacing;
    const target = direct ? 0 : firstInQueue + Math.min(slot, queueLimit) * spacing + slotOffset;
    const fraction = 1 - eta / approachSeconds;
    const progress = direct ? fraction : fraction * (2 - fraction);
    const distance = Math.max(minimum, outside + (target - outside) * progress);
    const opacity = !direct && slot >= queueLimit ? Math.min(1, eta / .8) : 1;
    car(ctx, lane, distance, opacity);
    minimum = distance + spacing;
  }

  if (queue > queueLimit) {
    const tail = firstInQueue + queueLimit * spacing;
    ctx.font = "700 19px system-ui";
    ctx.textAlign = "center";
    ctx.fillStyle = "#f1f5fd";
    ctx.fillText("+" + (queue - queueLimit), lane.x + lane.backX * tail + lane.backY * 37, lane.y + lane.backY * tail - lane.backX * 31);
    ctx.textAlign = "start";
  }
}

function drawExit(ctx, lane, elapsed, type) {
  if (type === "salida" && elapsed < headStartSeconds) {
    car(ctx, lane, firstInQueue * (1 - elapsed / headStartSeconds));
    return;
  }
  const progress = type === "salida"
    ? (elapsed - headStartSeconds) / (queueExitSeconds - headStartSeconds)
    : elapsed / directExitSeconds;
  car(ctx, lane, -(lane.exit + carLength / 2) * progress);
}

export function drawIntersection(canvas, events, index, arrivals, time) {
  const drawing = surface(canvas);
  if (!drawing) return;
  const { ctx, width, height } = drawing;
  const { backdrop, scale, x, y, road, lanes, queueLimit } = stageLayout(canvas, width, height);
  ctx.drawImage(backdrop, 0, 0, width, height);
  ctx.scale(scale, scale);

  const [, , , phase, q1, q2] = events[index];
  signal(ctx, x - road - 18, y - road - 25, phase === 0);
  signal(ctx, x + road + 25, y + road + 23, phase === 2);

  const departures = [null, null];
  const exits = [];
  const first = lastEvent(events, time - queueExitSeconds) + 1;
  for (let position = first; position <= index; position++) {
    const event = events[position];
    const [at, type, laneNumber] = event;
    if (type === "salida" && laneNumber) {
      departures[laneNumber - 1] = event;
      exits.push(event);
    } else if (type === "paso" && time - at < directExitSeconds) {
      exits.push(event);
    }
  }

  drawApproach(ctx, lanes[0], 0, arrivals[0], time, q1, queueLimit, departures[0]);
  drawApproach(ctx, lanes[1], 1, arrivals[1], time, q2, queueLimit, departures[1]);
  for (const [at, type, laneNumber] of exits) {
    drawExit(ctx, lanes[laneNumber - 1], time - at, type);
  }
}

export function queueSeries(events, lane, start, end) {
  const column = 3 + lane;
  const first = Math.max(0, lastEvent(events, start));
  const points = [[start, events[first][column]]];
  for (let index = first + 1; index < events.length && events[index][0] <= end; index++) {
    const [time] = events[index];
    const queue = events[index][column];
    if (queue !== points.at(-1)[1]) points.push([time, queue]);
  }
  points.push([end, points.at(-1)[1]]);
  return points;
}

export function drawPlot(canvas, sets, options) {
  const drawing = surface(canvas);
  if (!drawing) return;
  const { ctx, width, height } = drawing;
  const left = 45;
  const right = width - 20;
  const top = 13;
  const bottom = height - 29;
  const [start, end] = options.range;
  let max = 1;
  for (const set of sets) {
    for (const [, value] of set.points) max = Math.max(max, value);
  }
  const interval = 10 ** Math.floor(Math.log10(max / 4));
  const tick = Math.max(options.step ? 1 : 0, Math.ceil(max / 4 / interval) * interval);
  const ceiling = 4 * tick;
  const x = value => left + (value - start) * (right - left) / (end - start);
  const y = value => bottom - value * (bottom - top) / ceiling;

  ctx.font = "12px system-ui";
  ctx.fillStyle = "#52647a";
  ctx.textAlign = "right";
  for (let index = 0; index <= 4; index++) {
    const value = index * tick;
    const row = y(value);
    stroke(ctx, "#dce5ef", 1, [[left, row], [right, row]]);
    ctx.fillText(String(Number(value.toFixed(2))), left - 7, row + 4);
  }
  const divisions = width < 460 ? 3 : 4;
  ctx.textAlign = "center";
  for (let index = 0; index <= divisions; index++) {
    const value = start + index * (end - start) / divisions;
    const column = x(value);
    stroke(ctx, "#edf1f6", 1, [[column, top], [column, bottom]]);
    ctx.fillText(options.label(value), column, bottom + 18);
  }
  for (const { points, color } of sets) {
    const path = [];
    points.forEach(([time, value], index) => {
      if (index > 0 && options.step) path.push([x(time), y(points[index - 1][1])]);
      path.push([x(time), y(value)]);
    });
    stroke(ctx, color, 2, path);
    if (!options.step) {
      for (const [time, value] of points) {
        ctx.beginPath();
        ctx.arc(x(time), y(value), 3.5, 0, 2 * Math.PI);
        ctx.fillStyle = color;
        ctx.fill();
      }
    }
  }
  if (Number.isFinite(options.cursor)) {
    const column = x(options.cursor);
    stroke(ctx, "#425671", 1.5, [[column, top], [column, bottom]], [4, 4]);
  }
}
