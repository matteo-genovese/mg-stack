// mg-stack template: import boundaries for a TypeScript/JavaScript project.
// Needs, in the project: bun add -d dependency-cruiser typescript (dependency-cruiser parses .ts through the project's TypeScript).
// Copy to the repo root, adapt the paths to your layout, run:
//   bunx dependency-cruiser src --config .dependency-cruiser.cjs
// Layout assumed (mg-architecture): src/modules/<domain>/{transport,services,repositories,schemas}/...
/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    {
      name: "no-circular",
      severity: "error",
      comment: "Circular imports hide the real dependency direction.",
      from: {},
      to: { circular: true },
    },
    {
      name: "no-catch-all-modules",
      severity: "error",
      comment: "No utils/helpers/common dumping grounds: name modules by capability.",
      from: {},
      to: { path: "(^|/)(utils|helpers|common|misc)(\\.[cm]?[jt]sx?$|/)" },
    },
    {
      name: "transport-skips-services",
      severity: "error",
      comment: "Transport calls services, never repositories directly.",
      from: { path: "^src/modules/[^/]+/transport" },
      to: { path: "^src/modules/[^/]+/repositories" },
    },
    {
      name: "inner-layers-never-import-transport",
      severity: "error",
      comment: "Services and repositories don't know about HTTP/RPC/CLI.",
      from: { path: "^src/modules/[^/]+/(services|repositories)" },
      to: { path: "^src/modules/[^/]+/transport" },
    },
    {
      name: "modules-talk-through-their-public-index",
      severity: "error",
      comment: "Another domain module is imported only through its index file.",
      from: { path: "^src/modules/([^/]+)/" },
      to: {
        path: "^src/modules/[^/]+/",
        pathNot: ["^src/modules/$1/", "^src/modules/[^/]+/index\\.[cm]?[jt]sx?$"],
      },
    },
    {
      name: "no-orphans",
      severity: "warn",
      comment: "A file nobody imports is dead code or a missing entry point.",
      from: { orphan: true, pathNot: ["\\.d\\.ts$", "(^|/)\\.[^/]+\\.[cm]?[jt]s$", "(^|/)(index|main)\\.[cm]?[jt]sx?$"] },
      to: {},
    },
  ],
  options: {
    doNotFollow: { path: "node_modules" },
    tsPreCompilationDeps: true,
  },
};
