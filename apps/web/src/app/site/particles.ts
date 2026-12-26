// The landing's particle field. Decorative only: nothing here is a reading.
// The shell's brain pours into four waves (src/noha/lanes.ts) and the particles carry on from
// there: they stream along the waves, curl into an ear with an earbud that sends a signal out,
// lock into a lattice, collapse into one signature and land on a ledger line as the story scrolls.
import {
  BufferAttribute,
  BufferGeometry,
  Camera,
  CustomBlending,
  MaxEquation,
  OneFactor,
  Points,
  RawShaderMaterial,
  Scene,
  Vector2,
  Vector3,
  WebGLRenderer,
} from "three";
import { FOCAL, isWide, story, WAVES } from "@/noha/lanes";
import { earForm, latticePoints, seeds } from "./mind";

type Place = readonly [shift: number, lift: number, scale: number];
// The form at each stage, in world units: the traces, the ear, the lattice, the seal and the
// ledger. Wide screens keep each form away from the copy that describes it; the ear sits right of
// its copy, so its signal runs out towards the edge. Narrow screens keep every form in the upper
// part of the screen. The still in home.css draws the traces in the same place.
const placements: Record<"wide" | "narrow", Place[]> = {
  wide: [WAVES.wide, [0.62, 0.02, 1.05], [1.2, 0.02, 1.12], [-1.18, 0.02, 1.34], [0, 0.18, 1]],
  narrow: [WAVES.narrow, [-0.32, 0.62, 0.62], [0, 0.56, 0.78], [0, 0.58, 0.9], [0, 0.98, 0.62]],
};

/** Eases between the places for the stages either side of `stage`. */
function placement(stage: number, list: Place[]): Place {
  const last = list.length - 1;
  const k = Math.max(0, Math.min(last, Math.floor(stage)));
  const from = list[k] as Place;
  const to = list[Math.min(last, k + 1)] as Place;
  const x = Math.max(0, Math.min(1, stage - k));
  const e = x * x * (3 - 2 * x);
  return [0, 1, 2].map((i) => from[i] + (to[i] - from[i]) * e) as unknown as Place;
}

/**
 * The story position: 0 at the traces. Each beat after the first morphs the field into the next
 * stage while it rises from 75% to 15% down the screen, then holds.
 */
function storyStage(beats: HTMLElement[]) {
  let stage = 0;
  for (const beat of beats) {
    const top = beat.getBoundingClientRect().top;
    stage += Math.min(1, Math.max(0, (innerHeight * 0.75 - top) / (innerHeight * 0.6)));
  }
  return stage;
}

const EAR = earForm();
// GLSL ES 1.0 needs a decimal point in every float literal.
const float = (n: number) => n.toFixed(4);
const vec2 = ([x = 0, y = 0]: readonly number[]) => `vec2(${float(x)}, ${float(y)})`;
const LAST = float(placements.wide.length - 1);

const vertex = /* glsl */ `
precision highp float;
attribute vec3 aLattice;
attribute vec4 aSeed;
uniform vec4 uEar[${EAR.slots}];
uniform float uTime;
uniform float uStage;
uniform float uSize;
uniform vec3 uPlace;
uniform vec2 uProj;
uniform vec3 uInk;
uniform vec3 uAccent;
varying vec4 vColor;

mat3 yaw(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c); }
mat3 pitch(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, s, 0.0, -s, c); }

// One of the four waves: the same line as height() in src/noha/lanes.ts.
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
  bool winding = k == 0.0;
  bool leaving = k == 1.0;
  float order = winding
    ? fract(aSeed.y + t * (0.03 + 0.008 * strand))
    : (leaving ? (3.0 - strand + aSeed.z) * 0.25 : aSeed.z);
  float spread = winding || leaving ? 0.5 : 0.35;
  float f = clamp((uStage - k - order * spread) / (1.0 - spread), 0.0, 1.0);
  float s = min(k + f, ${LAST});
  vec3 lattice = yaw(t * 0.1) * pitch(0.55) * aLattice;
  vec3 lane = trace(aSeed, t);
  float glow;
  float bright;
  float grain;
  vec3 heard = ear(aSeed, t, glow, bright, grain);
  vec3 p = mix(lane, heard, smoothstep(0.0, 1.0, s));
  p = mix(p, lattice, smoothstep(1.0, 2.0, s));
  p = mix(p, seal(aSeed, t), smoothstep(2.0, 3.0, s));
  p = mix(p, ledger(aSeed), smoothstep(3.0, 4.0, s));
  p += (aSeed.xyz - 0.5) * (winding ? 0.06 : 0.18) * sin(f * 3.1416);
  p *= uPlace.z;
  p.x += uPlace.x;
  p.y += uPlace.y;
  vec3 view = p - vec3(0.0, 0.0, 5.2);
  gl_Position = vec4(view.x * uProj.x, view.y * uProj.y, 0.0, -view.z);

  float streaming = 1.0 - smoothstep(0.0, 1.0, s);
  float ends = smoothstep(-1.6, -1.1, lane.x) * smoothstep(2.6, 2.2, lane.x);
  float events = spike(aSeed, t) * streaming;
  float hearing = smoothstep(0.0, 1.0, s) * (1.0 - smoothstep(1.0, 2.0, s));

  float alpha = (0.34 + 0.52 * aSeed.y) * smoothstep(-2.4, 0.8, p.z);
  alpha *= mix(1.0, ends, streaming) * mix(1.0, bright, hearing);

  float tint = step(0.93, aSeed.x);
  float charge = clamp(events * 0.9 + tint * 0.8, 0.0, 1.0);
  vec3 color = mix(uInk, uAccent, mix(charge, glow, hearing));

  gl_PointSize = uSize * (0.55 + aSeed.w * 0.9) * (1.0 + 0.5 * events) * mix(1.0, grain, hearing)
    / -view.z;
  vColor = vec4(color * alpha, alpha);
}
`;

const fragment = /* glsl */ `
precision mediump float;
varying vec4 vColor;
void main() {
  float d = length(gl_PointCoord - 0.5);
  if (d > 0.5) discard;
  gl_FragColor = vColor * (1.0 - smoothstep(0.32, 0.5, d));
}
`;

type Options = {
  /** The beats whose scroll position drives the morph, one for each stage. */
  beats: HTMLElement[];
  onReady: () => void;
  onFail: () => void;
};

export function mount(host: HTMLElement, { beats, onReady, onFail }: Options) {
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

  const lattice = new BufferAttribute(latticePoints(count), 3);
  const geometry = new BufferGeometry()
    .setAttribute("position", lattice)
    .setAttribute("aLattice", lattice)
    .setAttribute("aSeed", new BufferAttribute(seeds(count), 4));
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
  const uniforms = {
    uTime: { value: 0 },
    uStage: { value: 0 },
    uSize: { value: 10 },
    uPlace: { value: new Vector3(0, 0, 1) },
    uProj: { value: new Vector2(1, 1) },
    uInk: { value: color("--field-ink", "#f2ede4") },
    uAccent: { value: color("--field-accent", "#5b6eff") },
    uEar: { value: EAR.points },
  };
  const material = new RawShaderMaterial({
    uniforms,
    vertexShader: vertex,
    fragmentShader: fragment,
    transparent: true,
    depthTest: false,
    depthWrite: false,
    // Overlapping particles keep the brighter colour, so dense lines never burn out.
    blending: CustomBlending,
    blendEquation: MaxEquation,
    blendSrc: OneFactor,
    blendDst: OneFactor,
  });
  const particles = new Points(geometry, material);
  particles.frustumCulled = false;
  const scene = new Scene().add(particles);
  // The shader projects the points itself; three.js only needs a camera to render.
  const camera = new Camera();

  let width = 1;
  let height = 1;
  function resize() {
    width = Math.max(1, host.clientWidth);
    height = Math.max(1, host.clientHeight);
    renderer.setSize(width, height, false);
    uniforms.uProj.value.set(FOCAL / (width / height), FOCAL);
  }
  const sizes = new ResizeObserver(resize);
  sizes.observe(host);
  resize();
  const list = () => (isWide(width, height) ? placements.wide : placements.narrow);

  // The first beat is where the story starts, so only the ones after it move it on.
  const marks = beats.slice(1);
  let stage = storyStage(marks);
  let place = placement(stage, list());
  let frame = 0;
  let last = performance.now();
  let compiled = false;
  let visible = true;
  let stopped = false;
  let shown = false;
  function draw(now: number) {
    const real = Math.max(0, (now - last) / 1000);
    last = now;
    // Motion advances at most 50 ms a frame; smoothing uses real time (up to 0.5 s), so the
    // morph keeps up with the scroll even when frames are throttled.
    // The shell keeps the time while it draws, so both draw the same waves.
    if (story.t === uniforms.uTime.value) story.t += Math.min(0.05, real);
    const blend = 1 - Math.exp(-Math.min(0.5, real) * 4);
    stage += (storyStage(marks) - stage) * blend;
    const target = placement(stage, list());
    place = place.map((v, i) => v + ((target[i] ?? v) - v) * blend) as unknown as Place;
    const [shift, lift, scale] = place;
    uniforms.uTime.value = story.t;
    uniforms.uStage.value = stage;
    uniforms.uPlace.value.set(shift, lift, scale);
    uniforms.uSize.value = (small ? 11 : 10) * dpr * Math.sqrt(Math.max(0.5, scale));
    // Nobody sees it before the brain has poured. The first frame gets everything ready.
    if (!shown || host.style.opacity !== "0") renderer.render(scene, camera);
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
    canvas.removeEventListener("webglcontextlost", lost);
    geometry.dispose();
    material.dispose();
    renderer.dispose();
    canvas.remove();
  }
  return stop;
}
