import type { Config } from 'tailwindcss'

const config: Config = {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        bg:       '#0a0a0a',
        surface:  '#111111',
        surface2: '#1a1a1a',
        surface3: '#222222',
        border:   '#2a2a2a',
        border2:  '#333333',
        muted:    '#888888',
        dim:      '#555555',
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
    },
  },
  plugins: [],
}

export default config
