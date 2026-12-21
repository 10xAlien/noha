import { palette, posterArt } from "./mind";

// A still of the lit mind for the first paint, reduced motion and browsers without WebGL. It
// matches the field's first frame; Field.tsx seats it in the same place.
const art = posterArt();
// The particles' ink at the key light's average strength.
const ink = "rgb(217 212 204)";

export function Poster() {
  return (
    <svg
      className="field__poster"
      viewBox="-500 -500 1000 1000"
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <filter
          id="poster-body"
          x="-20%"
          y="-20%"
          width="140%"
          height="140%"
          colorInterpolationFilters="sRGB"
        >
          <feGaussianBlur stdDeviation="9" />
        </filter>
      </defs>
      <path
        d={art.body}
        filter="url(#poster-body)"
        opacity="0.97"
        fill="none"
        stroke={palette.night}
        strokeWidth={art.bodyWidth}
        strokeLinecap="round"
      />
      <g fill="none" strokeLinecap="round">
        {art.layers.map(({ d, accent, opacity, width }) => (
          <path
            key={`${accent}-${opacity}-${width}`}
            d={d}
            stroke={accent ? palette.volt : ink}
            strokeOpacity={opacity}
            strokeWidth={width}
          />
        ))}
      </g>
    </svg>
  );
}
