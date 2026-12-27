const paths = {
  shield: "M12 2 21 6v5q0 7-9 11-9-4-9-11V6Z M8 11l3 3 5-6",
  moon: "M21 14a9.4 9.4 0 0 1-11-11A9.5 9.5 0 1 0 21 14Z",
  sun: "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0 M12 1v2m0 18v2M1 12h2m18 0h2M4 4l2 2m12 12 2 2M20 4l-2 2M6 18l-2 2",
  text: "M4 3h16v15H9l-5 4zM8 8h8m-8 5h5",
  image: "M3 4h18v16H3z M4 17l5-6 4 4 3-4 4 5 M8 8h1",
  url: "M9 15l6-6m-5-2 3-3a5 5 0 1 1 7 7l-3 3M7 10l-3 3a5 5 0 0 0 7 7l3-3",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3m-4 4v3",
  scan: "M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5m0-3h18",
  download: "M12 2v13m-5-5 5 5 5-5M4 16v5h16v-5",
};
export function Icon({ name }: { name: keyof typeof paths }) {
  return (
    <svg
      aria-hidden="true"
      width="22"
      height="22"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={paths[name]} />
    </svg>
  );
}
export function Shield() {
  return (
    <svg className="art" aria-hidden="true" viewBox="0 0 440 300" fill="none">
      <defs>
        <linearGradient id="glass" x2=".85" y2="1">
          <stop stopColor="#62fff4" />
          <stop offset=".52" stopColor="#138ba4" />
          <stop offset="1" stopColor="#10305a" />
        </linearGradient>
        <linearGradient id="face" x2="1" y2=".65">
          <stop stopColor="#138d9d" />
          <stop offset="1" stopColor="#052649" />
        </linearGradient>
        <path
          id="crest"
          d="M220 50 Q259 77 303 82 L303 139 Q303 208 220 250 Q137 208 137 139 L137 82 Q181 77 220 50Z"
        />
      </defs>
      <g stroke="#47dfeb" strokeOpacity=".33">
        {[105, 128, 149].map((r) => (
          <circle
            key={r}
            cx="220"
            cy="150"
            r={r}
            strokeDasharray={r === 149 ? "2 7" : undefined}
          />
        ))}
        <ellipse
          cx="220"
          cy="150"
          rx="213"
          ry="70"
          transform="rotate(-17 220 150)"
        />
        <path d="M8 105h90l55 55m140-19 50 50h84M35 230h92l25-25m140-100 48-48h66" />
      </g>
      <g stroke="#94fffa" strokeWidth="2">
        <use href="#crest" fill="url(#glass)" />
        <use
          href="#crest"
          transform="translate(22 15) scale(.9)"
          fill="url(#face)"
        />
        <path
          d="M220 63V237Q295 198 295 140V88Q255 85 220 63"
          stroke="none"
          fill="#03244c"
          opacity=".35"
        />
        <path
          d="M184 146l25 25 48-54"
          strokeWidth="15"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </g>
      {[
        [105, 105, "text"],
        [347, 191, "url"],
      ].map(([x, y, name]) => (
        <g key={name} transform={"translate(" + x + " " + y + ")"}>
          <circle r="25" fill="#0a3853" stroke="#36cfde" />
          <g transform="translate(-12 -12)" color="#65f6f1">
            <Icon name={name as "text" | "url"} />
          </g>
        </g>
      ))}
      {[
        [60, 230],
        [343, 57],
        [386, 191],
        [170, 32],
        [258, 272],
        [44, 105],
      ].map(([x, y]) => (
        <g key={x} fill="#51fff3">
          <circle cx={x} cy={y} r="8" opacity=".14" />
          <circle cx={x} cy={y} r="3" />
        </g>
      ))}
    </svg>
  );
}
