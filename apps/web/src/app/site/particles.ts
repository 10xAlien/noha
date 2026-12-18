// The landing's particle field: one Points object and one draw call.
// The particles form a mind, stream along four EEG traces, lock into a lattice,
// collapse into one signature and land on a ledger line as the story scrolls.
// Decorative only: nothing here is a reading.
import {
  BufferAttribute,
  BufferGeometry,
  NormalBlending,
  PerspectiveCamera,
  Points,
  Scene,
  ShaderMaterial,
  Vector3,
  WebGLRenderer,
} from "three";
import { mindPoints, random } from "./mind";

const vertex = /* glsl */ `
uniform float uTime;
uniform float uStage;
uniform float uSize;
uniform float uShift;
uniform float uLift;
uniform float uHeroLift;
uniform float uFit;
uniform float uPull;
uniform vec3 uPointer;
attribute vec3 aMind;
attribute vec3 aLattice;
attribute vec4 aSeed;
varying float vAlpha;
varying float vTint;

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

void main() {
  float t = uTime;
  // Each particle leaves a little later than the last, and every one has arrived by the next stage.
  float k = floor(uStage);
  float f = clamp((uStage - k - aSeed.z * 0.35) / 0.65, 0.0, 1.0);
  float s = min(k + f, 4.0);
  vec3 mind = yaw(t * 0.07) * pitch(-0.12) * aMind * (1.0 + 0.016 * sin(t * 0.9));
  vec3 d = uPointer - mind;
  mind += d * 0.24 * uPull * exp(-dot(d.xy, d.xy) * 2.4);
  vec3 lattice = yaw(t * 0.1) * pitch(0.55) * aLattice;
  vec3 lane = trace(aSeed, t);
  vec3 p = mind;
  p = mix(p, lane, smoothstep(0.0, 1.0, s));
  p = mix(p, lattice, smoothstep(1.0, 2.0, s));
  p = mix(p, seal(aSeed, t), smoothstep(2.0, 3.0, s));
  p = mix(p, ledger(aSeed), smoothstep(3.0, 4.0, s));
  p += (aSeed.xyz - 0.5) * 0.18 * sin(f * 3.1416);
  p *= uFit;
  p.x += uShift;
  p.y += uLift + uHeroLift * (1.0 - smoothstep(0.0, 1.0, s));
  vec4 view = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * view;
  gl_PointSize = uSize * (0.55 + aSeed.w * 0.9) / -view.z;
  float streaming = smoothstep(0.0, 1.0, s) * (1.0 - smoothstep(1.0, 2.0, s));
  float ends = smoothstep(-1.6, -1.1, lane.x) * smoothstep(2.6, 2.2, lane.x);
  vAlpha = (0.38 + 0.5 * aSeed.y) * smoothstep(-2.4, 0.8, p.z) * mix(1.0, ends, streaming);
  vTint = step(0.86, aSeed.x);
}
`;

const fragment = /* glsl */ `
uniform vec3 uInk;
uniform vec3 uAccent;
varying float vAlpha;
varying float vTint;
void main() {
  float d = length(gl_PointCoord - 0.5);
  if (d > 0.5) discard;
  gl_FragColor = vec4(mix(uInk, uAccent, vTint), vAlpha * (1.0 - smoothstep(0.34, 0.5, d)));
}
`;

// A cubic lattice: bright nodes joined by dotted edges.
function latticePoints(count: number, seed = 5) {
  const rand = random(seed);
  const side = 5;
  const gap = 1.2 / (side - 1);
  const at = (n: number) => (n - (side - 1) / 2) * gap;
  const out = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    const p = [0, 1, 2].map(() => at(Math.floor(rand() * side)));
    if (rand() < 0.6) {
      const axis = Math.floor(rand() * 3);
      p[axis] = at(0) + (Math.floor(rand() * (side - 1)) + rand()) * gap;
    } else {
      for (let a = 0; a < 3; a++) p[a] += (rand() - 0.5) * 0.02;
    }
    out.set(p, i * 3);
  }
  return out;
}

function seeds(count: number, seed = 11) {
  const rand = random(seed);
  return Float32Array.from({ length: count * 4 }, rand);
}

// Story position: 0 at the hero. Each chapter pins its text for a while, so the field morphs
// into stage n while chapter n rises from 75% to 15% down the screen, then holds.
function storyStage(marks: HTMLElement[]) {
  let stage = 0;
  for (const mark of marks.slice(1)) {
    const top = mark.getBoundingClientRect().top;
    stage += Math.min(1, Math.max(0, (innerHeight * 0.75 - top) / (innerHeight * 0.6)));
  }
  return stage;
}

export function mount(host: HTMLElement, ready: () => void) {
  const small = matchMedia("(max-width: 767px), (pointer: coarse)").matches;
  const count = small ? 2600 : 6400;
  const renderer = new WebGLRenderer({
    antialias: false,
    alpha: true,
    powerPreference: "low-power",
  });
  renderer.setPixelRatio(Math.min(devicePixelRatio, small ? 1.5 : 1.75));
  renderer.setClearColor(0x000000, 0);
  const canvas = renderer.domElement;
  host.append(canvas);

  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new BufferAttribute(new Float32Array(count * 3), 3));
  geometry.setAttribute("aMind", new BufferAttribute(mindPoints(count), 3));
  geometry.setAttribute("aLattice", new BufferAttribute(latticePoints(count), 3));
  geometry.setAttribute("aSeed", new BufferAttribute(seeds(count), 4));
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
    uSize: { value: (small ? 8 : 9.5) * renderer.getPixelRatio() },
    uShift: { value: 0 },
    uLift: { value: 0 },
    uHeroLift: { value: 0 },
    uFit: { value: 1 },
    uPull: { value: 0 },
    uPointer: { value: new Vector3(9, 9, 0) },
    uInk: { value: color("--ink-50", "#f4f5f7") },
    uAccent: { value: color("--blue-300", "#8fb3ff") },
  };
  const material = new ShaderMaterial({
    uniforms,
    vertexShader: vertex,
    fragmentShader: fragment,
    transparent: true,
    depthWrite: false,
    blending: NormalBlending,
  });
  const points = new Points(geometry, material);
  points.frustumCulled = false;
  const scene = new Scene();
  scene.add(points);
  const camera = new PerspectiveCamera(35, 1, 0.1, 40);
  camera.position.set(0, 0, 5.2);

  const marks = Array.from(document.querySelectorAll<HTMLElement>("[data-stage]"));
  let width = 0;
  let height = 0;
  function resize() {
    width = host.clientWidth;
    height = host.clientHeight;
    renderer.setSize(width, height, false);
    camera.aspect = width / Math.max(1, height);
    camera.updateProjectionMatrix();
  }
  const sizes = new ResizeObserver(resize);
  sizes.observe(host);
  resize();

  let aim = { x: 9, y: 9, pull: 0 };
  function point(event: PointerEvent) {
    if (event.pointerType === "touch") return;
    const half = Math.tan((camera.fov * Math.PI) / 360) * camera.position.z;
    const { uShift, uLift, uHeroLift, uFit } = uniforms;
    aim = {
      x:
        (((event.clientX / innerWidth) * 2 - 1) * half * camera.aspect - uShift.value) / uFit.value,
      y:
        ((1 - (event.clientY / innerHeight) * 2) * half - uLift.value - uHeroLift.value) /
        uFit.value,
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
  let compiled = false;
  let stopped = false;
  let visible = true;
  let shown = false;
  let elapsed = 0;
  function draw(now: number) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    elapsed += dt;
    const blend = 1 - Math.exp(-dt * 4);
    const wide = camera.aspect > 1.15;
    const stage = storyStage(marks);
    uniforms.uTime.value = elapsed;
    uniforms.uStage.value += (stage - uniforms.uStage.value) * blend;
    // Wide screens keep the field right of the text; narrow ones lift a smaller field above it.
    uniforms.uShift.value += ((wide ? 1.3 : 0) - uniforms.uShift.value) * blend;
    uniforms.uLift.value += ((wide ? 0 : 0.6) - uniforms.uLift.value) * blend;
    uniforms.uHeroLift.value += ((wide ? -0.08 : 0) - uniforms.uHeroLift.value) * blend;
    uniforms.uFit.value += ((wide ? 1 : 0.72) - uniforms.uFit.value) * blend;
    uniforms.uPull.value += (aim.pull - uniforms.uPull.value) * blend;
    const pointer = uniforms.uPointer.value;
    pointer.set(
      pointer.x + (aim.x - pointer.x) * blend,
      pointer.y + (aim.y - pointer.y) * blend,
      0,
    );
    renderer.render(scene, camera);
    if (!shown) {
      shown = true;
      ready();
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
  // Compile the shaders off the main thread where the GPU allows, then start drawing.
  renderer
    .compileAsync(scene, camera)
    .catch(() => undefined)
    .then(() => {
      compiled = true;
      run();
    });

  return () => {
    stopped = true;
    cancelAnimationFrame(frame);
    watcher.disconnect();
    sizes.disconnect();
    document.removeEventListener("visibilitychange", run);
    removeEventListener("pointermove", point);
    document.documentElement.removeEventListener("pointerleave", leave);
    geometry.dispose();
    material.dispose();
    renderer.dispose();
    canvas.remove();
  };
}
