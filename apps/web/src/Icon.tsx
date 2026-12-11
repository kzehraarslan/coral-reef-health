import type { ReactNode } from 'react';

const paths: Record<string, ReactNode> = {
  upload: <path d="M12 16V3m-5 5 5-5 5 5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4" />,
  arrow: <path d="M4 12h16m-6-6 6 6-6 6" />,
  download: <path d="M12 3v13m-5-5 5 5 5-5M4 17v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" />,
  reset: <path d="M4 10a8 8 0 1 1 2 8M4 4v6h6" />,
  expand: <path d="M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5" />,
  close: <path d="m6 6 12 12M6 18 18 6" />,
  compare: <path d="M12 3v18M8 7H4v10h4m8-10h4v10h-4" />,
  info: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v6m0-10v1" />
    </>
  ),
};
export function Icon({ name }: { name: keyof typeof paths }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
      {paths[name]}
    </svg>
  );
}
