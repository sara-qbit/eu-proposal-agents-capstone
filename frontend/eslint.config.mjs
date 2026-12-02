import { dirname } from "path";
import { fileURLToPath } from "url";
import { FlatCompat } from "@eslint/eslintrc";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const compat = new FlatCompat({ baseDirectory: __dirname });

const eslintConfig = [
  ...compat.extends("next/core-web-vitals", "next/typescript"),
  {
    ignores: ["node_modules/**", ".next/**", "out/**", "next-env.d.ts", "e2e-report/**", "test-results/**"],
  },
  {
    // v2.3: no silent failures. A failed save, load or agent call is reported (lib/errors.tsx).
    files: ["src/**"],
    rules: {
      "no-empty": ["error", { allowEmptyCatch: false }],
      "no-restricted-syntax": [
        "error",
        {
          selector:
            "CallExpression[callee.property.name='catch'] > :function[body.type='BlockStatement'][body.body.length=0]",
          message: "Do not swallow errors: report them with useErrors().report(...) so the user sees them.",
        },
        {
          // `no-empty` lets `catch { /* ignore */ }` through: a comment is not a statement
          selector: "CatchClause > BlockStatement.body[body.length=0]",
          message: "Do not swallow errors: handle or report them (a comment alone is not handling).",
        },
      ],
    },
  },
  {
    // views are converted from the mockup HTML (scripts/mockup_to_jsx.py)
    files: ["src/views/**"],
    rules: {
      "@typescript-eslint/no-explicit-any": "off",
      "@typescript-eslint/ban-ts-comment": "off",
      "@typescript-eslint/no-unused-vars": "off",
    },
  },
];

export default eslintConfig;
