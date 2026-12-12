/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Helvetica Neue', 'Helvetica', 'Arial', 'sans-serif'],
        display: ['Georgia', 'Times New Roman', 'serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Consolas', 'monospace'],
      },
      colors: {
        // Existing utility consumers share the new brand tokens in both themes.
        slate: Object.fromEntries(
          [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950].map((tone) => [
            tone,
            `rgb(var(--neutral-${tone}) / <alpha-value>)`,
          ])
        ),
        blue: {
          50: '#fbefe7',
          100: '#f5dccb',
          200: '#edc4a8',
          300: '#e4b797',
          400: '#dfaa84',
          500: '#b95531',
          600: '#a24225',
          700: '#85351e',
          800: '#71331f',
          900: '#53291b',
          950: '#382016',
        },
        white: '#fbfaf5',
        industrial: { 950: '#1b2018', 900: '#262c21', 850: '#30372a', 800: '#3b4433' },
      },
      borderRadius: { lg: '5px', xl: '6px', '2xl': '8px', '3xl': '10px' },
      boxShadow: { sm: 'none', xs: 'none', md: 'none' },
    },
  },
  plugins: [],
};
