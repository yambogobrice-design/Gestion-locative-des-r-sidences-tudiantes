import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  resolve: {
    tsconfigPaths: true,
  },
  test: {
    environment: 'jsdom',
    include: ['lib/__tests__/**/*.test.ts', 'lib/__tests__/**/*.test.tsx', 'Component/__tests__/**/*.test.tsx'],
  },
})
