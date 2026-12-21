// The landing's particle field. Decorative only: nothing here is a reading.
// The particles form a mind, stream along four EEG traces, curl into an ear with an earbud that
// sends a signal out, lock into a lattice, collapse into one signature and land on a ledger
// line as the story scrolls. The mind is lit by a warm key light, an electric rim from behind
// and a slow wave of activity that crosses the form. Before the particles, an occluder pass
// draws a soft dark body from the mind's own points, so the display type set behind the canvas
// is masked by the form itself.
import {
  AddEquation,
  BufferAttribute,
  BufferGeometry,
  Camera,
  CustomBlending,
  MaxEquation,
  OneFactor,
  OneMinusSrcAlphaFactor,
  Points,
  RawShaderMaterial,
  Scene,
  Vector2,
  Vector3,
  WebGLRenderer,
} from "three";
import { earForm, latticePoints, mindPoints, START_PITCH, START_YAW, seeds } from "./mind";
import {
  FOV,
  HALF,
  heroPlacement,
  type Place,
  placement,
  placements,
  storyStage,
  type Word,
  wide,
} from "./placement";

const EAR = earForm();
// GLSL ES 1.0 needs a decimal point in every float literal.
const float = (n: number) => n.toFixed(4);
const vec2 = ([x = 0, y = 0]: readonly number[]) => `vec2(${float(x)}, ${float(y)})`;
const LAST = float(placements.wide.length - 1);

const vertex = /* glsl */ `
precision highp float;
attribute vec3 aMind;
attribute vec3 aLattice;
attribute vec4 aSeed;
uniform vec4 uEar[${EAR.slots}];
uniform float uTime;
uniform float uStage;
uniform float uSize;
uniform float uOccSize;
uniform vec3 uPlace;
uniform float uPull;
uniform vec3 uPointer;
uniform vec2 uProj;
uniform float uPass;
uniform vec3 uInk;
uniform vec3 uAccent;
uniform vec3 uBg;
uniform float uOcclude;
varying vec4 vColor;
varying float vBody;

mat3 yaw(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c); }
mat3 pitch(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, s, 0.0, -s, c); }

vec3 trace(vec4 s, float t) {
  float lane = floor(s.x * 4.0);
  float x = fract(s.y + t * (0.03 + 0.008 * lane)) * 2.0 - 1.0;
  float k = x * 6.2832;
  float wave = 0.10 * sin(k * (2.0 + lane) + t * 1.1 + lane * 1.9)
             + 0.045 * sin(k * (9.0 + 2.0 * lane) - t * 1.7)
             + 0.02 * sin(k * 21.0 + lane);
  float event = fract(x * 0.5 + 0.5 - t * 0.06 + lane * 0.31) - 0.5;
  wave += 0.2 * exp(-event * event * 260.0) * (mod(lane, 2.0) < 1.0 ? 1.0 : -1.0);
  return vec3(x * 2.1 + 0.5, 0.8 - lane * 0.53 + wave + (s.w - 0.5) * 0.018, (s.z - 0.5) * 0.1);
}

float spike(vec4 s, float t) {
  float lane = floor(s.x * 4.0);
  float x = fract(s.y + t * (0.03 + 0.008 * lane)) * 2.0 - 1.0;
  float event = fract(x * 0.5 + 0.5 - t * 0.06 + lane * 0.31) - 0.5;
  return exp(-event * event * 160.0);
}

vec3 seal(vec4 s, float t) {
  float ring = floor(s.x * 7.0);
  float r = 0.16 + ring * 0.085 + (s.w - 0.5) * 0.012;
  float a = s.y * 6.2832 + t * (0.07 + 0.015 * ring) * (mod(ring, 2.0) < 1.0 ? 1.0 : -1.0);
  return pitch(0.35) * vec3(cos(a) * r, sin(a) * r, (s.z - 0.5) * 0.04);
}

vec3 ledger(vec4 s) {
  if (s.x < 0.55) return vec3((s.y * 2.0 - 1.0) * 3.4, -0.9 + (s.w - 0.5) * 0.008, 0.0);
  if (s.x < 0.72) return vec3((floor(s.y * 14.0) - 6.5) * 0.48, -0.9 + s.w * 0.11, 0.0);
  return vec3((s.y - 0.5) * 0.62, -0.88 + s.w * 0.28, (s.z - 0.5) * 0.04);
}

// The ear's outlines, as the first point and the point count of each in uEar.
const vec2 HELIX = ${vec2(EAR.parts.helix)};
const vec2 ANTIHELIX = ${vec2(EAR.parts.antihelix)};
const vec2 ROOT = ${vec2(EAR.parts.root)};
const vec2 TRAGUS = ${vec2(EAR.parts.tragus)};
const vec2 HEAD = ${vec2(EAR.parts.head)};
const vec2 TIP = ${vec2(EAR.parts.tip)};
const vec2 STEM = ${vec2(EAR.parts.stem)};
const vec2 HEAD_CENTRE = ${vec2(EAR.head.centre)};
const vec2 HEAD_RADII = ${vec2(EAR.head.radii)};
const float HEAD_TURN = ${float(EAR.head.turn)};
const vec2 E0 = ${vec2(EAR.electrodes[0] ?? [])};
const vec2 E1 = ${vec2(EAR.electrodes[1] ?? [])};
const vec2 E2 = ${vec2(EAR.electrodes[2] ?? [])};
const vec2 OUTLET = ${vec2(EAR.outlet)};
// The signal runs this far from the outlet; it stays flat while it crosses the ear.
const float SIGNAL = 1.95;
const float LEAD = 0.42;

vec2 earPoint(float i) {
  vec4 pair = uEar[int(i * 0.5)];
  return mod(i, 2.0) < 0.5 ? pair.xy : pair.zw;
}

vec2 along(vec2 part, float u) {
  float x = clamp(u, 0.0, 1.0) * (part.y - 1.0);
  float i = min(floor(x), part.y - 2.0);
  return mix(earPoint(part.x + i), earPoint(part.x + i + 1.0), x - i);
}

// The signal's height at distance x from the outlet: an EEG-like wave with sharp spikes that
// streams outward once it has left the ear, and fades before its end.
float signal(float x, float t, out float peak) {
  float q = x - t * 0.16;
  float w = 0.085 * sin(q * 8.5 + 1.3) + 0.04 * sin(q * 21.0 - t * 0.7) + 0.018 * sin(q * 47.0 + 0.7);
  float d = (fract(q * 1.3 + 0.3) - 0.5) / 0.05;
  peak = exp(-0.5 * d * d);
  w -= 0.13 * d * 1.6487 * peak;
  float grow = smoothstep(LEAD, LEAD + 0.3, x) * (1.0 - smoothstep(SIGNAL - 0.5, SIGNAL, x));
  peak *= grow;
  return w * grow;
}

// Each trace bends into a part of the ear at the same place along its length, so the lanes curl
// into the ear and keep streaming along it: the forehead channels draw the ear, TP9 the earbud
// and TP10 the signal it sends out, over a fainter echo. Glow is the accent, bright scales the
// alpha and grain the point size.
vec3 ear(vec4 s, float t, out float glow, out float bright, out float grain) {
  float lane = floor(s.x * 4.0);
  float u = fract(s.y + t * (0.03 + 0.008 * lane));
  float pick = fract(s.z * 7.31 + s.w * 3.17);
  glow = 0.0;
  bright = 1.0;
  grain = 1.0;
  vec3 p;
  if (lane < 1.5) {
    vec2 part = HELIX;
    float depth = 0.02;
    float strength = 1.0;
    if (lane > 0.5 && pick > 0.34) {
      // The inner folds sit a step behind the rim.
      part = pick < 0.78 ? ANTIHELIX : (pick < 0.9 ? ROOT : TRAGUS);
      depth = pick < 0.78 ? 0.05 : (pick < 0.9 ? -0.03 : 0.04);
      strength = 0.72;
    }
    p = vec3(along(part, u), depth);
    // The open ends fade, so particles slip in and out of view as they stream.
    bright = strength * smoothstep(0.0, 0.06, u) * smoothstep(1.0, 0.94, u);
    glow = step(0.96, pick) * 0.85;
  } else if (lane < 2.5) {
    if (pick < 0.62) {
      // The earbud's outline: head, stem and eartip.
      vec2 part = pick < 0.34 ? HEAD : (pick < 0.54 ? STEM : TIP);
      p = vec3(along(part, u), pick < 0.54 ? 0.12 : 0.08);
      bright = 1.3;
    } else if (pick < 0.86) {
      // A soft fill, so the head reads as a solid shell.
      float r = 0.9 * sqrt(fract(s.y * 5.7 + s.w * 1.3));
      float a = u * 6.2832;
      vec2 q = vec2(cos(a) * HEAD_RADII.x, sin(a) * HEAD_RADII.y) * r;
      float c = cos(HEAD_TURN);
      float n = sin(HEAD_TURN);
      p = vec3(HEAD_CENTRE + vec2(q.x * c - q.y * n, q.x * n + q.y * c), 0.11);
      bright = 0.4;
      grain = 0.8;
    } else {
      // Three electrodes on the eartip, pulsing in turn.
      float k = floor(fract(s.y * 3.3 + s.w * 1.7) * 3.0);
      vec2 e = k < 0.5 ? E0 : (k < 1.5 ? E1 : E2);
      float a = s.w * 6.2832;
      p = vec3(e + vec2(cos(a), sin(a)) * 0.008 * sqrt(s.y), 0.13);
      float beat = 0.5 + 0.5 * sin(t * 2.4 - k * 1.3);
      glow = 1.0;
      bright = 0.45 + 0.45 * beat;
      grain = 1.2 + 0.5 * beat;
    }
  } else {
    float echo = step(0.7, pick);
    float x = mix(u * SIGNAL, LEAD + u * (SIGNAL - LEAD), echo);
    float peak;
    float y = signal(x - echo * 0.08, t, peak);
    p = vec3(OUTLET.x + x, OUTLET.y + mix(y, 0.55 * y - 0.26, echo), -0.02 * echo);
    float tail = 1.0 - smoothstep(SIGNAL - 0.45, SIGNAL, x);
    bright = tail * mix(1.15 * smoothstep(0.0, 0.05, x), 0.4 * smoothstep(LEAD, LEAD + 0.25, x), echo);
    glow = (1.0 - echo) * clamp(0.5 + peak, 0.0, 1.0);
    grain = mix(1.0 + 0.5 * peak, 1.25, echo);
  }
  p += vec3(vec2(s.w, fract(s.z * 3.7)) - 0.5, s.z - 0.5) * vec3(0.008, 0.008, 0.03);
  // The ear and earbud sway a little about the outlet, so the signal never leaves its source.
  if (lane < 2.5) {
    vec3 o = vec3(OUTLET, 0.0);
    p = o + yaw(0.12 * sin(t * 0.31)) * (p - o);
  }
  return p;
}

void main() {
  float t = uTime;
  // Each particle leaves a little later than the last, and every one has arrived by the next
  // stage. The traces wind into the ear in order along their length, so each reads as one
  // thread drawn into it, and the ear lets go signal first, so the signal carries on into the
  // lattice. Every other change staggers its particles at random.
  float k = floor(uStage);
  float strand = floor(aSeed.x * 4.0);
  bool winding = k == 1.0;
  bool leaving = k == 2.0;
  float order = winding
    ? fract(aSeed.y + t * (0.03 + 0.008 * strand))
    : (leaving ? (3.0 - strand + aSeed.z) * 0.25 : aSeed.z);
  float spread = winding || leaving ? 0.5 : 0.35;
  float f = clamp((uStage - k - order * spread) / (1.0 - spread), 0.0, 1.0);
  float s = min(k + f, ${LAST});
  mat3 turn = yaw(t * 0.07) * pitch(${START_PITCH.toFixed(2)});
  vec3 mind = turn * aMind * (1.0 + 0.016 * sin(t * 0.9));
  vec3 d = uPointer - mind;
  mind += d * 0.24 * uPull * exp(-dot(d.xy, d.xy) * 2.4);
  vec3 lattice = yaw(t * 0.1) * pitch(0.55) * aLattice;
  vec3 lane = trace(aSeed, t);
  float glow;
  float bright;
  float grain;
  vec3 heard = ear(aSeed, t, glow, bright, grain);
  vec3 p = mind;
  p = mix(p, lane, smoothstep(0.0, 1.0, s));
  p = mix(p, heard, smoothstep(1.0, 2.0, s));
  p = mix(p, lattice, smoothstep(2.0, 3.0, s));
  p = mix(p, seal(aSeed, t), smoothstep(3.0, 4.0, s));
  p = mix(p, ledger(aSeed), smoothstep(4.0, 5.0, s));
  p += (aSeed.xyz - 0.5) * (winding ? 0.06 : 0.18) * sin(f * 3.1416);
  p *= uPlace.z;
  p.x += uPlace.x;
  p.y += uPlace.y;
  vec3 view = p - vec3(0.0, 0.0, 5.2);
  gl_Position = vec4(view.x * uProj.x, view.y * uProj.y, 0.0, -view.z);

  // 1 while the particle still belongs to the mind, 0 once it has streamed away.
  float held = 1.0 - smoothstep(0.0, 0.55, s);

  if (uPass < 0.5) {
    // The occluder: a soft dark body cut from the mind's own points, without the thin stem.
    gl_PointSize = uOccSize / -view.z;
    vColor = vec4(uBg, 1.0) * (uOcclude * held * smoothstep(-0.8, -0.56, aMind.y));
    vBody = 1.0;
    return;
  }

  // A warm key from the upper left, an electric rim from behind on the right and a slow wave
  // of activity that crosses the mind from back to front.
  vec3 n = normalize(turn * (aMind / vec3(0.67, 0.62, 0.92)));
  float key = max(dot(n, normalize(vec3(-0.55, 0.7, 0.55))), 0.0);
  float rim = pow(1.0 - abs(n.z), 2.0) * smoothstep(-0.15, 0.75, dot(n, normalize(vec3(0.9, 0.1, -0.45))));
  float wave = dot(aMind, vec3(0.22, 0.38, 0.86));
  float front = mod(t * 0.3, 3.8) - 1.9;
  float pulse = exp(-pow((wave - front) * 8.0, 2.0)) * held;

  float streaming = smoothstep(0.0, 1.0, s) * (1.0 - smoothstep(1.0, 2.0, s));
  float ends = smoothstep(-1.6, -1.1, lane.x) * smoothstep(2.6, 2.2, lane.x);
  float events = spike(aSeed, t) * streaming;
  float hearing = smoothstep(1.0, 2.0, s) * (1.0 - smoothstep(2.0, 3.0, s));

  float depth = smoothstep(-2.4, 0.8, p.z);
  float alpha = (0.34 + 0.52 * aSeed.y) * depth * mix(1.0, ends, streaming);
  alpha *= mix(1.0, 0.55 + 0.75 * key, held) * (1.0 + 0.9 * pulse) * mix(1.0, bright, hearing);

  float tint = step(0.93, aSeed.x);
  float charge = clamp(rim * 0.6 * held + pulse * 0.85 + events * 0.9 + tint * 0.8, 0.0, 1.0);
  charge = mix(charge, glow, hearing);
  vec3 light = uInk * mix(1.0, 0.62 + 0.5 * key, held);
  vec3 color = mix(light, uAccent, charge);

  gl_PointSize = uSize * (0.55 + aSeed.w * 0.9) * (1.0 + 0.7 * pulse + 0.5 * events)
    * mix(1.0, grain, hearing) / -view.z;
  vColor = vec4(color * alpha, alpha);
  vBody = 0.0;
}
`;

const fragment = /* glsl */ `
precision mediump float;
varying vec4 vColor;
varying float vBody;
void main() {
  float d = length(gl_PointCoord - 0.5);
  if (d > 0.5) discard;
  float edge = vBody > 0.5 ? 1.0 - smoothstep(0.24, 0.5, d) : 1.0 - smoothstep(0.32, 0.5, d);
  gl_FragColor = vColor * edge;
}
`;

type Options = {
  /** Marks whose scroll position drives the morph from stage to stage. */
  stages: HTMLElement[];
  /** The display word, measured at scroll 0, that the mind sits above on narrow screens. */
  anchor: () => Word;
  onReady: () => void;
  onFail: () => void;
};

export function mount(host: HTMLElement, { stages, anchor, onReady, onFail }: Options) {
  const small = matchMedia("(max-width: 767px), (pointer: coarse)").matches;
  const count = small ? 4200 : 6400;
  const dpr = Math.min(devicePixelRatio || 1, small ? 1.5 : 1.75);
  const renderer = new WebGLRenderer({
    antialias: false,
    alpha: true,
    powerPreference: "low-power",
    failIfMajorPerformanceCaveat: true,
  });
  renderer.setPixelRatio(dpr);
  renderer.setClearColor(0x000000, 0);
  const canvas = renderer.domElement;
  host.append(canvas);

  const mind = new BufferAttribute(mindPoints(count), 3);
  const attributes = {
    position: mind,
    aMind: mind,
    aLattice: new BufferAttribute(latticePoints(count), 3),
    aSeed: new BufferAttribute(seeds(count), 4),
  };
  const geometry = (points: number) => {
    const shape = new BufferGeometry();
    for (const [name, attribute] of Object.entries(attributes)) shape.setAttribute(name, attribute);
    shape.setDrawRange(0, points);
    return shape;
  };
  const style = getComputedStyle(host);
  const color = (name: string, fallback: string) => {
    const probe = document.createElement("span");
    probe.style.color = style.getPropertyValue(name).trim() || fallback;
    host.append(probe);
    const [r = 255, g = 255, b = 255] = (
      getComputedStyle(probe).color.match(/\d+(\.\d+)?/g) ?? []
    ).map(Number);
    probe.remove();
    return new Vector3(r / 255, g / 255, b / 255);
  };
  const gl = renderer.getContext();
  const [, largest = 64] =
    (gl.getParameter(gl.ALIASED_POINT_SIZE_RANGE) as Float32Array | null) ?? [];
  const uniforms = {
    uTime: { value: 0 },
    uStage: { value: 0 },
    uSize: { value: 10 },
    uOccSize: { value: 0 },
    uPlace: { value: new Vector3(0, 0, 1) },
    uPull: { value: 0 },
    uPointer: { value: new Vector3(9, 9, 0) },
    uProj: { value: new Vector2(1, 1) },
    uInk: { value: color("--field-ink", "#f2ede4") },
    uAccent: { value: color("--field-accent", "#5b6eff") },
    uBg: { value: color("--field-bg", "#0b0a09") },
    uOcclude: { value: 0.97 },
    uEar: { value: EAR.points },
  };
  const material = (pass: number) =>
    new RawShaderMaterial({
      uniforms: { ...uniforms, uPass: { value: pass } },
      vertexShader: vertex,
      fragmentShader: fragment,
      transparent: true,
      depthTest: false,
      depthWrite: false,
      blending: CustomBlending,
      blendSrc: OneFactor,
      blendDst: OneFactor,
      // The body keeps one smooth silhouette however many points overlap; the lit particles add.
      ...(pass
        ? {
            blendEquation: AddEquation,
            blendSrcAlpha: OneFactor,
            blendDstAlpha: OneMinusSrcAlphaFactor,
          }
        : { blendEquation: MaxEquation }),
    });
  const body = new Points(geometry(small ? 900 : 1100), material(0));
  const particles = new Points(geometry(count), material(1));
  body.renderOrder = 0;
  particles.renderOrder = 1;
  const scene = new Scene();
  for (const points of [body, particles]) {
    points.frustumCulled = false;
    scene.add(points);
  }
  // The shaders project the points themselves; three.js only needs a camera to render.
  const camera = new Camera();

  const focal = 1 / Math.tan(FOV / 2);
  let width = 1;
  let height = 1;
  let hero = placements.wide[0] as Place;
  const seat = () => {
    hero = heroPlacement(anchor(), width, height);
  };
  function resize() {
    width = Math.max(1, host.clientWidth);
    height = Math.max(1, host.clientHeight);
    renderer.setSize(width, height, false);
    uniforms.uProj.value.set(focal / (width / height), focal);
    seat();
  }
  const sizes = new ResizeObserver(resize);
  sizes.observe(host);
  resize();
  document.fonts?.ready.then(seat);
  const list = (): Place[] => [
    hero,
    ...(wide(width, height) ? placements.wide : placements.narrow).slice(1),
  ];

  const state = { stage: 0, place: placement(0, list()), pull: 0, pointer: [9, 9] };
  let aim = { x: 9, y: 9, pull: 0 };
  function point(event: PointerEvent) {
    if (event.pointerType !== "mouse") return;
    const [shift, lift, scale] = state.place;
    aim = {
      x: (((event.clientX / innerWidth) * 2 - 1) * HALF * (width / height) - shift) / scale,
      y: ((1 - (event.clientY / innerHeight) * 2) * HALF - lift) / scale,
      pull: 1,
    };
  }
  function leave() {
    aim.pull = 0;
  }
  addEventListener("pointermove", point, { passive: true });
  document.documentElement.addEventListener("pointerleave", leave);

  let frame = 0;
  let last = performance.now();
  // Start where the poster was drawn, so the swap from poster to WebGL is seamless.
  let elapsed = START_YAW / 0.07;
  let compiled = false;
  let visible = true;
  let stopped = false;
  let shown = false;
  function draw(now: number) {
    const real = Math.max(0, (now - last) / 1000);
    last = now;
    // Motion advances at most 50 ms a frame; smoothing uses real time (up to 0.5 s), so the
    // morph keeps up with the scroll even when frames are throttled.
    elapsed += Math.min(0.05, real);
    const blend = 1 - Math.exp(-Math.min(0.5, real) * 4);
    state.stage += (storyStage(stages) - state.stage) * blend;
    const target = placement(state.stage, list());
    state.place = state.place.map((v, i) => v + ((target[i] ?? v) - v) * blend) as Place;
    state.pull += (aim.pull - state.pull) * blend;
    state.pointer = state.pointer.map((v, i) => v + ((i ? aim.y : aim.x) - v) * blend);
    const [shift, lift, scale] = state.place;
    // World units to device pixels at the focal plane.
    const unit = (height / (2 * HALF)) * dpr;
    uniforms.uTime.value = elapsed;
    uniforms.uStage.value = state.stage;
    uniforms.uPlace.value.set(shift, lift, scale);
    uniforms.uPull.value = state.pull;
    uniforms.uPointer.value.set(state.pointer[0] ?? 9, state.pointer[1] ?? 9, 0);
    uniforms.uSize.value = (small ? 11 : 10) * dpr * Math.sqrt(Math.max(0.5, scale));
    uniforms.uOccSize.value = Math.min(largest, 0.27 * scale * unit) * 5.2;
    body.visible = state.stage < 0.6;
    renderer.render(scene, camera);
    if (!shown) {
      shown = true;
      onReady();
    }
    frame = requestAnimationFrame(draw);
  }
  function run() {
    cancelAnimationFrame(frame);
    if (compiled && !stopped && visible && !document.hidden) {
      last = performance.now();
      frame = requestAnimationFrame(draw);
    }
  }
  const watcher = new IntersectionObserver(([entry]) => {
    visible = entry?.isIntersecting ?? true;
    run();
  });
  watcher.observe(host);
  document.addEventListener("visibilitychange", run);

  function fail() {
    stop();
    onFail();
  }
  function lost(event: Event) {
    event.preventDefault();
    fail();
  }
  canvas.addEventListener("webglcontextlost", lost);
  renderer.debug.onShaderError = fail;
  // Compile the shaders off the main thread where the GPU allows, then start drawing.
  renderer
    .compileAsync(scene, camera)
    .catch(() => undefined)
    .then(() => {
      compiled = true;
      run();
    });

  function stop() {
    if (stopped) return;
    stopped = true;
    cancelAnimationFrame(frame);
    watcher.disconnect();
    sizes.disconnect();
    document.removeEventListener("visibilitychange", run);
    removeEventListener("pointermove", point);
    document.documentElement.removeEventListener("pointerleave", leave);
    canvas.removeEventListener("webglcontextlost", lost);
    for (const points of [body, particles]) {
      points.geometry.dispose();
      (points.material as RawShaderMaterial).dispose();
    }
    renderer.dispose();
    canvas.remove();
  }
  return stop;
}
