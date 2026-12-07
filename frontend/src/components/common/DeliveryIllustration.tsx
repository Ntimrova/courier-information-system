/** Фірмова ілюстрація для шапки сторінок входу/реєстрації та відстеження. */

export function DeliveryIllustration({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 480 320"
      className={className}
      role="img"
      aria-label="Кур'єр на скутері везе посилку містом"
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1B5E9B" stopOpacity="0.16" />
          <stop offset="100%" stopColor="#1B5E9B" stopOpacity="0.02" />
        </linearGradient>
      </defs>

      <rect x="0" y="0" width="480" height="320" rx="24" fill="url(#sky)" />

      {/* Дорога */}
      <rect x="0" y="246" width="480" height="10" fill="#1B5E9B" opacity="0.18" />
      <rect x="20" y="250" width="26" height="4" rx="2" fill="#1B5E9B" opacity="0.4" />
      <rect x="80" y="250" width="26" height="4" rx="2" fill="#1B5E9B" opacity="0.4" />
      <rect x="140" y="250" width="26" height="4" rx="2" fill="#1B5E9B" opacity="0.4" />

      {/* Будівлі на фоні */}
      <rect x="30" y="150" width="46" height="96" rx="4" fill="#1B5E9B" opacity="0.12" />
      <rect x="86" y="120" width="56" height="126" rx="4" fill="#1B5E9B" opacity="0.08" />
      <rect x="360" y="140" width="50" height="106" rx="4" fill="#E07A2F" opacity="0.1" />
      <rect x="416" y="110" width="46" height="136" rx="4" fill="#1B5E9B" opacity="0.08" />

      {/* Пунктирний маршрут */}
      <path
        d="M 60 220 Q 180 150 260 200 T 430 190"
        fill="none"
        stroke="#E07A2F"
        strokeWidth="3"
        strokeDasharray="2 10"
        strokeLinecap="round"
      />
      <circle cx="430" cy="190" r="7" fill="#E07A2F" />
      <circle cx="430" cy="190" r="3" fill="white" />

      {/* Скутер кур'єра */}
      <g transform="translate(150,170)">
        <ellipse cx="60" cy="78" rx="90" ry="8" fill="#1B5E9B" opacity="0.08" />
        <circle cx="18" cy="72" r="16" fill="#2C2C2A" />
        <circle cx="18" cy="72" r="7" fill="#F1EFE8" />
        <circle cx="100" cy="72" r="16" fill="#2C2C2A" />
        <circle cx="100" cy="72" r="7" fill="#F1EFE8" />
        <path
          d="M18 72 L48 40 L88 40 L100 72"
          stroke="#1B5E9B"
          strokeWidth="6"
          fill="none"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <rect x="40" y="14" width="34" height="30" rx="6" fill="#E07A2F" />
        <rect x="46" y="20" width="22" height="18" rx="3" fill="white" opacity="0.5" />
        <circle cx="70" cy="34" r="14" fill="#F4C0B0" />
        <path
          d="M58 26 Q70 14 84 24"
          stroke="#2C2C2A"
          strokeWidth="6"
          fill="none"
          strokeLinecap="round"
        />
        <rect x="64" y="40" width="20" height="26" rx="6" fill="#1B5E9B" />
        <path d="M48 40 L30 24" stroke="#1B5E9B" strokeWidth="6" strokeLinecap="round" />
        <circle cx="26" cy="20" r="5" fill="#E07A2F" />
      </g>

      {/* Швидкісні лінії */}
      <path
        d="M120 200 H150"
        stroke="#E07A2F"
        strokeWidth="4"
        strokeLinecap="round"
        opacity="0.6"
      />
      <path
        d="M110 214 H146"
        stroke="#E07A2F"
        strokeWidth="4"
        strokeLinecap="round"
        opacity="0.4"
      />
    </svg>
  );
}
