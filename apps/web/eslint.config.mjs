import next from "@next/eslint-plugin-next";
import ts from "typescript-eslint";
export default [
  { ignores: [".next/**", "next-env.d.ts"] },
  ...ts.configs.recommended,
  {
    files: ["app/**/*.{ts,tsx}"],
    plugins: { "@next/next": next },
    rules: {
      ...next.configs.recommended.rules,
      ...next.configs["core-web-vitals"].rules,
    },
  },
];
