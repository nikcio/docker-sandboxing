# Changelog

## [5.4.0](https://github.com/nikcio/docker-sandboxing/compare/v5.3.0...v5.4.0) (2027-01-01)


### Features

* **mixins:** add github-auth mixin for workloads without a github credential ([#243](https://github.com/nikcio/docker-sandboxing/issues/243)) ([ba81a6a](https://github.com/nikcio/docker-sandboxing/commit/ba81a6a26947877b0ac69bbaebed2d4b2207b108))


### Bug Fixes

* **mixins:** allow blob CDN redirect hosts in ghcr and gcr ([#240](https://github.com/nikcio/docker-sandboxing/issues/240)) ([34a8fa5](https://github.com/nikcio/docker-sandboxing/commit/34a8fa5f1545097cffada36267a2059af56a027d))
* **mixins:** default dotnetVersion to latest ([#245](https://github.com/nikcio/docker-sandboxing/issues/245)) ([1ea511f](https://github.com/nikcio/docker-sandboxing/commit/1ea511f277ab93f47b8a4153026af78a3ce1851d))
* **mixins:** export dotnet, go, and rust ENV/PATH for non-login shells ([#247](https://github.com/nikcio/docker-sandboxing/issues/247)) ([05e92b6](https://github.com/nikcio/docker-sandboxing/commit/05e92b6c7d4e12d0f46dafa555e8c2729915fbd5))
* **mixins:** make /opt/rustup and /opt/cargo owned by agent user ([#246](https://github.com/nikcio/docker-sandboxing/issues/246)) ([d620af9](https://github.com/nikcio/docker-sandboxing/commit/d620af9669c5150c6578c1340cebd29e04cac6b1))
* **mixins:** pass GITHUB_TOKEN alongside GH_TOKEN to GitHub hooks ([#242](https://github.com/nikcio/docker-sandboxing/issues/242)) ([3c07b29](https://github.com/nikcio/docker-sandboxing/commit/3c07b29347164a703e1615a4c066dbd9f509c809))
* **mixins:** pass WORKSPACE_DIR to env-guard startup hook ([#238](https://github.com/nikcio/docker-sandboxing/issues/238)) ([d7c6712](https://github.com/nikcio/docker-sandboxing/commit/d7c6712d9703d6836d38716831c1498f1b5b9daa))
* **mixins:** pass XDG_STATE_HOME to opencode-zeldoc model.json hook ([#239](https://github.com/nikcio/docker-sandboxing/issues/239)) ([9494578](https://github.com/nikcio/docker-sandboxing/commit/94945781649a401a234827258a454ceb355df2e1))
* **mixins:** pin :443 on unpinned network allow-list hosts ([#241](https://github.com/nikcio/docker-sandboxing/issues/241)) ([da2dd1c](https://github.com/nikcio/docker-sandboxing/commit/da2dd1c6e674752c972332901e26d036a0ea471b))

## [5.3.0](https://github.com/nikcio/docker-sandboxing/compare/v5.2.0...v5.3.0) (2026-12-21)


### Features

* **mixins:** add freeModels option to opencode mixin ([#235](https://github.com/nikcio/docker-sandboxing/issues/235)) ([3a95e54](https://github.com/nikcio/docker-sandboxing/commit/3a95e548216b2641cde6e9e638891cc20849e3a2))

## [5.2.0](https://github.com/nikcio/docker-sandboxing/compare/v5.1.0...v5.2.0) (2026-12-17)


### Features

* **mixins:** add gh-aw, gh-stack, and gh-skyline mixins ([#229](https://github.com/nikcio/docker-sandboxing/issues/229)) ([d2f22a8](https://github.com/nikcio/docker-sandboxing/commit/d2f22a840d849707fb384836e4ca8fefb0bc181b))
* **mixins:** add opencode-image-paste mixin ([#233](https://github.com/nikcio/docker-sandboxing/issues/233)) ([d2dae4d](https://github.com/nikcio/docker-sandboxing/commit/d2dae4d685bf2b49e4b4635402db2e7d0ccfc724))

## [5.1.0](https://github.com/nikcio/docker-sandboxing/compare/v5.0.0...v5.1.0) (2026-12-16)


### Features

* **mixins:** add gh-pr-artifact mixin and update gh CLI ([#228](https://github.com/nikcio/docker-sandboxing/issues/228)) ([aadf9bf](https://github.com/nikcio/docker-sandboxing/commit/aadf9bf8b44dae9b63a1eff150a284c42735ed02))
* **mixins:** add OpenCode model provider mixins ([#226](https://github.com/nikcio/docker-sandboxing/issues/226)) ([ce67e61](https://github.com/nikcio/docker-sandboxing/commit/ce67e61b6b5eb64bb6935eb83b24536d29836ade))

## [5.0.0](https://github.com/nikcio/docker-sandboxing/compare/v4.0.0...v5.0.0) (2026-12-13)


### ⚠ BREAKING CHANGES

* **mixins:** remove the deprecated v2 mixin tree ([#219](https://github.com/nikcio/docker-sandboxing/issues/219))

### Features

* **mixins:** register the sandbox MCP gateway in the opencode mixin ([#223](https://github.com/nikcio/docker-sandboxing/issues/223)) ([22d904f](https://github.com/nikcio/docker-sandboxing/commit/22d904fed7893c2cd6a5cf2295cbc29d66751c6d))
* **mixins:** remove the deprecated v2 mixin tree ([#219](https://github.com/nikcio/docker-sandboxing/issues/219)) ([eae1048](https://github.com/nikcio/docker-sandboxing/commit/eae1048b2e98b66b3b0c96af34d6286e28c093c1))


### Bug Fixes

* **release:** publish GitHub releases instead of leaving them as drafts ([#221](https://github.com/nikcio/docker-sandboxing/issues/221)) ([853f59e](https://github.com/nikcio/docker-sandboxing/commit/853f59eb6dc947327d95f785e74ef4915bcb59a2))

## [4.0.0](https://github.com/nikcio/docker-sandboxing/compare/v3.1.3...v4.0.0) (2026-11-28)


### ⚠ BREAKING CHANGES

* **mixins:** node and playwright drop the nvmVersion build arg and no longer ship nvm (no runtime Node version switching); version build args now default to lts/1/10.0/latest/stable instead of empty and validate against tighter patterns.
* **mixins:** the github-cli mixin no longer provides gh and the python mixin no longer provides uv/python; the ghVersion, pythonVersion, and uvVersion args are gone. Both now rely on the base image shipping gh, python3, pip, and uv.

### Features

* **mixins:** bake stack toolchains from official multi-arch images ([#218](https://github.com/nikcio/docker-sandboxing/issues/218)) ([adcbbc9](https://github.com/nikcio/docker-sandboxing/commit/adcbbc9881da8f31c5dbca807735751b73eab09c))
* **mixins:** drop installs the base image already ships ([#216](https://github.com/nikcio/docker-sandboxing/issues/216)) ([edb35f3](https://github.com/nikcio/docker-sandboxing/commit/edb35f3da9b8b246fea973b6db5ad1b8131901f3))


### Bug Fixes

* **mixins:** keep the dotnet muxer link a symlink so hostfxr resolves ([#211](https://github.com/nikcio/docker-sandboxing/issues/211)) ([447e30e](https://github.com/nikcio/docker-sandboxing/commit/447e30ead8ce25e0c7f8065a19ea56ce97a258d0))
* **mixins:** keep the go PATH links symlinks so GOROOT resolves ([#210](https://github.com/nikcio/docker-sandboxing/issues/210)) ([0cf09df](https://github.com/nikcio/docker-sandboxing/commit/0cf09df79d2fa734692375ae6dcdac356128a7f6))
* **mixins:** keep the node mixin default install off pre-release versions ([#208](https://github.com/nikcio/docker-sandboxing/issues/208)) ([d8dda78](https://github.com/nikcio/docker-sandboxing/commit/d8dda7800848b53ffc3e0888eb8ee99d6f06f1e1))
* **mixins:** keep the python interpreter links symlinks so the stdlib resolves ([#212](https://github.com/nikcio/docker-sandboxing/issues/212)) ([7da33fc](https://github.com/nikcio/docker-sandboxing/commit/7da33fcf3bed9215cb972150ec0d377576a5278e))
* **mixins:** ship libatomic and link the node launchers into the nvm tree ([#213](https://github.com/nikcio/docker-sandboxing/issues/213)) ([615e480](https://github.com/nikcio/docker-sandboxing/commit/615e480ce00edba248b7064c54a0b16a709d8917))

## [3.1.3](https://github.com/nikcio/docker-sandboxing/compare/v3.1.2...v3.1.3) (2026-11-15)


### Bug Fixes

* **mixins:** port the git identity lock to the v3 github-cli mixin ([#204](https://github.com/nikcio/docker-sandboxing/issues/204)) ([2939868](https://github.com/nikcio/docker-sandboxing/commit/2939868a67714153aaa5f623140bbe46c6a77050))

## [3.1.2](https://github.com/nikcio/docker-sandboxing/compare/v3.1.1...v3.1.2) (2026-11-14)


### Bug Fixes

* **mixins:** ship the full zsh tree in the v3 zsh mixin layer ([#189](https://github.com/nikcio/docker-sandboxing/issues/189)) ([a0af423](https://github.com/nikcio/docker-sandboxing/commit/a0af423f46d5ed3271e7aded94acebc747a76ed6))

## [3.1.1](https://github.com/nikcio/docker-sandboxing/compare/v3.1.0...v3.1.1) (2026-11-14)


### Bug Fixes

* **mixins:** unbreak v3 opencode and zsh startup ([#187](https://github.com/nikcio/docker-sandboxing/issues/187)) ([1301d9e](https://github.com/nikcio/docker-sandboxing/commit/1301d9e8da66a2ca033ce7796a728ed5f2fdeae7))

## [3.1.0](https://github.com/nikcio/docker-sandboxing/compare/v3.0.0...v3.1.0) (2026-11-14)


### Features

* **mixins:** add v3 kit format ports of every mixin ([#185](https://github.com/nikcio/docker-sandboxing/issues/185)) ([322de8e](https://github.com/nikcio/docker-sandboxing/commit/322de8ec1efb6dd487f1c9ba4c23f3e03c3521e4))
* **sandy:** add a capped diagnostic log under Settings → Advanced ([#163](https://github.com/nikcio/docker-sandboxing/issues/163)) ([0e3134e](https://github.com/nikcio/docker-sandboxing/commit/0e3134eb1f92222c3de6fff2208998e2edb5cd03))
* **sandy:** add close button to the sandbox details pane ([#138](https://github.com/nikcio/docker-sandboxing/issues/138)) ([3fb4698](https://github.com/nikcio/docker-sandboxing/commit/3fb4698791fdb481e412613fafa83f5ba6708a92))
* **sandy:** add delete with confirmation for saved templates ([#143](https://github.com/nikcio/docker-sandboxing/issues/143)) ([9a2827f](https://github.com/nikcio/docker-sandboxing/commit/9a2827f0184c09b17acbdac2143247d9b2b1649c))
* **sandy:** add Sandy desktop app for Docker Sandboxes ([#120](https://github.com/nikcio/docker-sandboxing/issues/120)) ([842a4e8](https://github.com/nikcio/docker-sandboxing/commit/842a4e8316513dfaafcdae8077c2b666ecf5fc26))
* **sandy:** add strict lint guardrails and edition 2024 ([#133](https://github.com/nikcio/docker-sandboxing/issues/133)) ([81d467a](https://github.com/nikcio/docker-sandboxing/commit/81d467a8c5882f730881316185a5491e6c165acb))
* **sandy:** compact home action cards and trim welcome text ([#152](https://github.com/nikcio/docker-sandboxing/issues/152)) ([d7f4acc](https://github.com/nikcio/docker-sandboxing/commit/d7f4acc906ea380000e0cb44136994885a17a785))
* **sandy:** migrate frontend tooling to Vite+ ([#125](https://github.com/nikcio/docker-sandboxing/issues/125)) ([b772a07](https://github.com/nikcio/docker-sandboxing/commit/b772a07ed48c8c14c0deec4adbfc98a78b979a7a))
* **sandy:** remove templates tip from sandbox inspector ([#139](https://github.com/nikcio/docker-sandboxing/issues/139)) ([4d8c731](https://github.com/nikcio/docker-sandboxing/commit/4d8c73126c211f6e5dce064ca6457e15f1d6bd00))
* **sandy:** show a coming soon dialog for unbuilt guide links ([#148](https://github.com/nikcio/docker-sandboxing/issues/148)) ([c0793d6](https://github.com/nikcio/docker-sandboxing/commit/c0793d683bc36fd488a33d5520c46aeadf66fcd7))
* **sandy:** show boot splash before revealing the window ([#137](https://github.com/nikcio/docker-sandboxing/issues/137)) ([0baadff](https://github.com/nikcio/docker-sandboxing/commit/0baadffdaf5c6f5e9dc181eff88f9bf87e524df1))
* **sandy:** use a recognizable circular-arrow refresh icon ([#141](https://github.com/nikcio/docker-sandboxing/issues/141)) ([ee584b5](https://github.com/nikcio/docker-sandboxing/commit/ee584b5776a2ece6e09dec96945b55b09b7c3f66))


### Bug Fixes

* **ci:** specify pnpm version directly in pnpm/action-setup ([#131](https://github.com/nikcio/docker-sandboxing/issues/131)) ([fd2353e](https://github.com/nikcio/docker-sandboxing/commit/fd2353e14c13a1708fa343c29e30618ae7af8be1))
* **release:** give publish job repo context for gh release edit ([#173](https://github.com/nikcio/docker-sandboxing/issues/173)) ([b23769d](https://github.com/nikcio/docker-sandboxing/commit/b23769d205da51db970342664e92e2efb0326325))
* Sandy release workflow ([#168](https://github.com/nikcio/docker-sandboxing/issues/168)) ([7415c7e](https://github.com/nikcio/docker-sandboxing/commit/7415c7eddb988f08858d60857b9d646691a3372a))
* **sandy:** deduplicate sbx CLI calls and read diagnose verdicts from the status field ([#179](https://github.com/nikcio/docker-sandboxing/issues/179)) ([af5463d](https://github.com/nikcio/docker-sandboxing/commit/af5463df01becd0b992f1b82f3e3b197e6e0ddfd))
* **sandy:** detect daemon state from JSON output only ([#145](https://github.com/nikcio/docker-sandboxing/issues/145)) ([cf3eeff](https://github.com/nikcio/docker-sandboxing/commit/cf3eeff6c4d54dfe9dedd81fe5f3944aa5eb3408))
* **sandy:** end run_via builder chain in spawn to avoid E0716 ([#178](https://github.com/nikcio/docker-sandboxing/issues/178)) ([599f7be](https://github.com/nikcio/docker-sandboxing/commit/599f7be1fdf633a59686ad7d1ea1b47d24e9ea26))
* **sandy:** fail loudly when sbx ls --json entries no longer match the schema ([#157](https://github.com/nikcio/docker-sandboxing/issues/157)) ([d0ee1c6](https://github.com/nikcio/docker-sandboxing/commit/d0ee1c67f21a29445c8591e3032955c7400ece49))
* **sandy:** fix Windows artifact collection paths ([#170](https://github.com/nikcio/docker-sandboxing/issues/170)) ([ae768dd](https://github.com/nikcio/docker-sandboxing/commit/ae768ddff41d4f6c9c87a0861da79b67272ab792))
* **sandy:** hard-code the built-in agent list ([#159](https://github.com/nikcio/docker-sandboxing/issues/159)) ([8d3b23c](https://github.com/nikcio/docker-sandboxing/commit/8d3b23c420078b386544ca63001f115730d0f989))
* **sandy:** keep command alive before hiding console window ([#177](https://github.com/nikcio/docker-sandboxing/issues/177)) ([f19c442](https://github.com/nikcio/docker-sandboxing/commit/f19c4427840e368067b7e0a03958fdcb9bd467c6))
* **sandy:** make Open start a stopped sandbox before connecting ([#140](https://github.com/nikcio/docker-sandboxing/issues/140)) ([6c01a88](https://github.com/nikcio/docker-sandboxing/commit/6c01a88817f03ebe174dd54af123ff140dc6541f))
* **sandy:** make the create flow usable with the default provider ([#149](https://github.com/nikcio/docker-sandboxing/issues/149)) ([cf5d137](https://github.com/nikcio/docker-sandboxing/commit/cf5d137095e6074c9c584f7be9e4ce9d6cca3b67))
* **sandy:** read sandbox listings through JSON only ([#175](https://github.com/nikcio/docker-sandboxing/issues/175)) ([ee5e572](https://github.com/nikcio/docker-sandboxing/commit/ee5e5721d83effbafd7405f9985cb74f1c6a67d9))
* **sandy:** read settings through JSON records only ([#158](https://github.com/nikcio/docker-sandboxing/issues/158)) ([727f463](https://github.com/nikcio/docker-sandboxing/commit/727f463ab8df95d09988bb9bbaac9fc82290961d))
* **sandy:** remove help and account buttons from the topbar ([#146](https://github.com/nikcio/docker-sandboxing/issues/146)) ([0362356](https://github.com/nikcio/docker-sandboxing/commit/03623569db728322b14328d65d34fb903da4d0b2))
* **sandy:** remove subtitle from the Sandboxes tab ([#151](https://github.com/nikcio/docker-sandboxing/issues/151)) ([11b35ce](https://github.com/nikcio/docker-sandboxing/commit/11b35cea37bdec0f33c96bef60c788ff00a3c683))
* **sandy:** show "No workspace" in inspector for mountless sandboxes ([#150](https://github.com/nikcio/docker-sandboxing/issues/150)) ([5c3ffaf](https://github.com/nikcio/docker-sandboxing/commit/5c3ffaf27e1c2f11a346b27f72127fd9d2f865c0))
* **sandy:** stop background child processes from opening console windows ([#176](https://github.com/nikcio/docker-sandboxing/issues/176)) ([83b6335](https://github.com/nikcio/docker-sandboxing/commit/83b63355236b747982da787561c2bfcd4e11c86f))

## [3.1.0-beta.3](https://github.com/nikcio/docker-sandboxing/compare/v3.1.0-beta.2...v3.1.0-beta.3) (2026-10-23)


### Bug Fixes

* **release:** give publish job repo context for gh release edit ([#173](https://github.com/nikcio/docker-sandboxing/issues/173)) ([b23769d](https://github.com/nikcio/docker-sandboxing/commit/b23769d205da51db970342664e92e2efb0326325))
* **sandy:** fail loudly when sbx ls --json entries no longer match the schema ([#157](https://github.com/nikcio/docker-sandboxing/issues/157)) ([d0ee1c6](https://github.com/nikcio/docker-sandboxing/commit/d0ee1c67f21a29445c8591e3032955c7400ece49))
* **sandy:** hard-code the built-in agent list ([#159](https://github.com/nikcio/docker-sandboxing/issues/159)) ([8d3b23c](https://github.com/nikcio/docker-sandboxing/commit/8d3b23c420078b386544ca63001f115730d0f989))

## [3.1.0-beta.2](https://github.com/nikcio/docker-sandboxing/compare/v3.1.0-beta.1...v3.1.0-beta.2) (2026-10-23)


### Bug Fixes

* **sandy:** fix Windows artifact collection paths ([#170](https://github.com/nikcio/docker-sandboxing/issues/170)) ([ae768dd](https://github.com/nikcio/docker-sandboxing/commit/ae768ddff41d4f6c9c87a0861da79b67272ab792))

## [3.1.0-beta.1](https://github.com/nikcio/docker-sandboxing/compare/v3.1.0-beta...v3.1.0-beta.1) (2026-10-18)


### Bug Fixes

* Sandy release workflow ([#168](https://github.com/nikcio/docker-sandboxing/issues/168)) ([7415c7e](https://github.com/nikcio/docker-sandboxing/commit/7415c7eddb988f08858d60857b9d646691a3372a))

## [3.1.0-beta](https://github.com/nikcio/docker-sandboxing/compare/v3.0.0...v3.1.0-beta) (2026-10-18)


### Features

* **sandy:** add close button to the sandbox details pane ([#138](https://github.com/nikcio/docker-sandboxing/issues/138)) ([3fb4698](https://github.com/nikcio/docker-sandboxing/commit/3fb4698791fdb481e412613fafa83f5ba6708a92))
* **sandy:** add delete with confirmation for saved templates ([#143](https://github.com/nikcio/docker-sandboxing/issues/143)) ([9a2827f](https://github.com/nikcio/docker-sandboxing/commit/9a2827f0184c09b17acbdac2143247d9b2b1649c))
* **sandy:** add Sandy desktop app for Docker Sandboxes ([#120](https://github.com/nikcio/docker-sandboxing/issues/120)) ([842a4e8](https://github.com/nikcio/docker-sandboxing/commit/842a4e8316513dfaafcdae8077c2b666ecf5fc26))
* **sandy:** add strict lint guardrails and edition 2024 ([#133](https://github.com/nikcio/docker-sandboxing/issues/133)) ([81d467a](https://github.com/nikcio/docker-sandboxing/commit/81d467a8c5882f730881316185a5491e6c165acb))
* **sandy:** compact home action cards and trim welcome text ([#152](https://github.com/nikcio/docker-sandboxing/issues/152)) ([d7f4acc](https://github.com/nikcio/docker-sandboxing/commit/d7f4acc906ea380000e0cb44136994885a17a785))
* **sandy:** migrate frontend tooling to Vite+ ([#125](https://github.com/nikcio/docker-sandboxing/issues/125)) ([b772a07](https://github.com/nikcio/docker-sandboxing/commit/b772a07ed48c8c14c0deec4adbfc98a78b979a7a))
* **sandy:** remove templates tip from sandbox inspector ([#139](https://github.com/nikcio/docker-sandboxing/issues/139)) ([4d8c731](https://github.com/nikcio/docker-sandboxing/commit/4d8c73126c211f6e5dce064ca6457e15f1d6bd00))
* **sandy:** show a coming soon dialog for unbuilt guide links ([#148](https://github.com/nikcio/docker-sandboxing/issues/148)) ([c0793d6](https://github.com/nikcio/docker-sandboxing/commit/c0793d683bc36fd488a33d5520c46aeadf66fcd7))
* **sandy:** show boot splash before revealing the window ([#137](https://github.com/nikcio/docker-sandboxing/issues/137)) ([0baadff](https://github.com/nikcio/docker-sandboxing/commit/0baadffdaf5c6f5e9dc181eff88f9bf87e524df1))
* **sandy:** use a recognizable circular-arrow refresh icon ([#141](https://github.com/nikcio/docker-sandboxing/issues/141)) ([ee584b5](https://github.com/nikcio/docker-sandboxing/commit/ee584b5776a2ece6e09dec96945b55b09b7c3f66))


### Bug Fixes

* **ci:** specify pnpm version directly in pnpm/action-setup ([#131](https://github.com/nikcio/docker-sandboxing/issues/131)) ([fd2353e](https://github.com/nikcio/docker-sandboxing/commit/fd2353e14c13a1708fa343c29e30618ae7af8be1))
* **sandy:** detect daemon state from JSON output only ([#145](https://github.com/nikcio/docker-sandboxing/issues/145)) ([cf3eeff](https://github.com/nikcio/docker-sandboxing/commit/cf3eeff6c4d54dfe9dedd81fe5f3944aa5eb3408))
* **sandy:** make Open start a stopped sandbox before connecting ([#140](https://github.com/nikcio/docker-sandboxing/issues/140)) ([6c01a88](https://github.com/nikcio/docker-sandboxing/commit/6c01a88817f03ebe174dd54af123ff140dc6541f))
* **sandy:** make the create flow usable with the default provider ([#149](https://github.com/nikcio/docker-sandboxing/issues/149)) ([cf5d137](https://github.com/nikcio/docker-sandboxing/commit/cf5d137095e6074c9c584f7be9e4ce9d6cca3b67))
* **sandy:** remove help and account buttons from the topbar ([#146](https://github.com/nikcio/docker-sandboxing/issues/146)) ([0362356](https://github.com/nikcio/docker-sandboxing/commit/03623569db728322b14328d65d34fb903da4d0b2))
* **sandy:** remove subtitle from the Sandboxes tab ([#151](https://github.com/nikcio/docker-sandboxing/issues/151)) ([11b35ce](https://github.com/nikcio/docker-sandboxing/commit/11b35cea37bdec0f33c96bef60c788ff00a3c683))
* **sandy:** show "No workspace" in inspector for mountless sandboxes ([#150](https://github.com/nikcio/docker-sandboxing/issues/150)) ([5c3ffaf](https://github.com/nikcio/docker-sandboxing/commit/5c3ffaf27e1c2f11a346b27f72127fd9d2f865c0))

## [3.0.0](https://github.com/nikcio/docker-sandboxing/compare/v2.3.0...v3.0.0) (2026-10-17)


### ⚠ BREAKING CHANGES

* **mixins:** the opencode mixin no longer installs Node/nvm and provider mixins no longer ship mixins.d/ fragments
* **mixins:** the mixins/opencode-update mixin is removed. Existing sandbox env files that compose it will fail to resolve; drop the line.
* **mixins:** run built-in agents, install opencode via mixin, move baseline config into owning mixins ([#111](https://github.com/nikcio/docker-sandboxing/issues/111))
* **mixins:** the mixins/browser mixin is removed. Existing sandbox env files that compose it will fail to resolve; drop the line.
* remove template images and per-stack kits, compose sandboxes from the built-in image + mixins ([#102](https://github.com/nikcio/docker-sandboxing/issues/102))
* **mixins:** the agents-md mixin no longer exists; composing mixins/agents-md in sbxenv.yaml fails.
* **mixins:** the git refs '#dir=mixins/zeldoc' and '#dir=mixins/copilot' no longer exist. Update pinned kit lines to '#dir=mixins/opencode-zeldoc' / '#dir=mixins/opencode-copilot'. The credential service name (zeldoc) and the opencode provider names are unchanged.

### Features

* **mixins:** add herdr mixin ([#100](https://github.com/nikcio/docker-sandboxing/issues/100)) ([3ba8e6d](https://github.com/nikcio/docker-sandboxing/commit/3ba8e6d40aaf3f7d0f5486b1339504a0ce4cf277))
* **mixins:** add repo-clone mixin ([#105](https://github.com/nikcio/docker-sandboxing/issues/105)) ([83a55da](https://github.com/nikcio/docker-sandboxing/commit/83a55da5d5d0482e9544805865ddd709807b4649))
* **mixins:** default git editor and merge pull in github-cli mixin ([#112](https://github.com/nikcio/docker-sandboxing/issues/112)) ([43dc1d9](https://github.com/nikcio/docker-sandboxing/commit/43dc1d9de6efc03d1dc0a822ec4977063a3af9be))
* **mixins:** make every installed version settable via kit args ([#116](https://github.com/nikcio/docker-sandboxing/issues/116)) ([59ddcd0](https://github.com/nikcio/docker-sandboxing/commit/59ddcd0307ebb9531bc21f77691f3b88fbbbdd21))
* **mixins:** remove agents-md mixin, move baseline to global-opencode-config ([#101](https://github.com/nikcio/docker-sandboxing/issues/101)) ([c30bab7](https://github.com/nikcio/docker-sandboxing/commit/c30bab71acdda7a11e9c5defc2e45722d6f517a3))
* **mixins:** remove browser mixin ([#108](https://github.com/nikcio/docker-sandboxing/issues/108)) ([38cb6f3](https://github.com/nikcio/docker-sandboxing/commit/38cb6f3a04b82c8f36e3bd2726a5b7c102bc71ba))
* **mixins:** remove opencode-update mixin ([#117](https://github.com/nikcio/docker-sandboxing/issues/117)) ([3fd9510](https://github.com/nikcio/docker-sandboxing/commit/3fd9510035375d547be70d32680db9c0001c556f))
* **mixins:** rename zeldoc/copilot mixins to opencode-zeldoc/opencode-copilot ([#99](https://github.com/nikcio/docker-sandboxing/issues/99)) ([d56e153](https://github.com/nikcio/docker-sandboxing/commit/d56e153b3f4392f2909b262042919afc6c1bfb7b))
* **mixins:** run built-in agents, install opencode via mixin, move baseline config into owning mixins ([#111](https://github.com/nikcio/docker-sandboxing/issues/111)) ([4890d4f](https://github.com/nikcio/docker-sandboxing/commit/4890d4fad42bd9fc8349628e6fb288b70aa873aa))
* **mixins:** switch opencode mixin to v2 curl install and self-contained provider config ([#118](https://github.com/nikcio/docker-sandboxing/issues/118)) ([947ecdf](https://github.com/nikcio/docker-sandboxing/commit/947ecdfa507fe88430a8beee5111fa23d19c0933))
* remove template images and per-stack kits, compose sandboxes from the built-in image + mixins ([#102](https://github.com/nikcio/docker-sandboxing/issues/102)) ([96201b0](https://github.com/nikcio/docker-sandboxing/commit/96201b01460babb3aae86ffee9bd8b64026fd392))


### Bug Fixes

* **mixins:** drop github-cli credential that conflicts with built-in agent kits ([#113](https://github.com/nikcio/docker-sandboxing/issues/113)) ([2488973](https://github.com/nikcio/docker-sandboxing/commit/248897312e3ff7b9478aa0f0952dfb2456c4e010))

## [2.3.0](https://github.com/nikcio/docker-sandboxing/compare/v2.2.1...v2.3.0) (2026-10-17)


### Features

* **mixins:** add zsh mixin with Oh My Zsh ([#93](https://github.com/nikcio/docker-sandboxing/issues/93)) ([2cb7c42](https://github.com/nikcio/docker-sandboxing/commit/2cb7c427836fc5cabf69848e03896bed9e7682c2))
* **mixins:** default zeldoc/zdev variant to high via opencode state file ([#94](https://github.com/nikcio/docker-sandboxing/issues/94)) ([6a96f40](https://github.com/nikcio/docker-sandboxing/commit/6a96f404aab059068f6bc9af5d10cfb27d3f579b))
* **scripts:** add guided sbx setup example scripts (bash + PowerShell) ([#89](https://github.com/nikcio/docker-sandboxing/issues/89)) ([c7fcd36](https://github.com/nikcio/docker-sandboxing/commit/c7fcd368313930edec1c77234923aa0101fd2b06))


### Bug Fixes

* **kit:** set C.UTF-8 locale in the stack kits to silence manpath warning ([#98](https://github.com/nikcio/docker-sandboxing/issues/98)) ([c002adb](https://github.com/nikcio/docker-sandboxing/commit/c002adb5684a7be16d504d737ce048ccd6f5e237))
* **kit:** set C.UTF-8 locale to silence manpath warning ([#97](https://github.com/nikcio/docker-sandboxing/issues/97)) ([795ef7c](https://github.com/nikcio/docker-sandboxing/commit/795ef7cd093aadb70e981575e446a959f47f5059))

## [2.2.1](https://github.com/nikcio/docker-sandboxing/compare/v2.2.0...v2.2.1) (2026-09-29)


### Bug Fixes

* **mixins:** upgrade stale distro go/dotnet to latest upstream release ([#87](https://github.com/nikcio/docker-sandboxing/issues/87)) ([ac19ccf](https://github.com/nikcio/docker-sandboxing/commit/ac19ccfec06cb64a66ac6d9aa3f9ba6ccce474a4))

## [2.2.0](https://github.com/nikcio/docker-sandboxing/compare/v2.1.0...v2.2.0) (2026-09-25)


### Features

* **mixins:** follow the updated Zeldoc connect guide in the zeldoc mixin ([#82](https://github.com/nikcio/docker-sandboxing/issues/82)) ([bc152d4](https://github.com/nikcio/docker-sandboxing/commit/bc152d462ba9fd076c765707b77892713d9325fb))

## [2.1.0](https://github.com/nikcio/docker-sandboxing/compare/v2.0.1...v2.1.0) (2026-09-20)


### Features

* **mixins:** force git committer identity from GH_TOKEN in github-cli mixin ([#79](https://github.com/nikcio/docker-sandboxing/issues/79)) ([e20b13a](https://github.com/nikcio/docker-sandboxing/commit/e20b13ae12754e0743d960fa5088712963c02b95))

## [2.0.1](https://github.com/nikcio/docker-sandboxing/compare/v2.0.0...v2.0.1) (2026-09-17)


### Bug Fixes

* **mixins:** keep unioned array keys across merge accumulation ([#75](https://github.com/nikcio/docker-sandboxing/issues/75)) ([e4b8a54](https://github.com/nikcio/docker-sandboxing/commit/e4b8a5452dcbafd305262abdeeea13365808ac90))

## [2.0.0](https://github.com/nikcio/docker-sandboxing/compare/v1.1.2...v2.0.0) (2026-09-16)


### ⚠ BREAKING CHANGES

* consolidate kits, clean up mixins and docs ([#73](https://github.com/nikcio/docker-sandboxing/issues/73))

### Code Refactoring

* consolidate kits, clean up mixins and docs ([#73](https://github.com/nikcio/docker-sandboxing/issues/73)) ([bd66f50](https://github.com/nikcio/docker-sandboxing/commit/bd66f5058a8e353937b42dc6ab0b002415d723d7))

## [1.1.2](https://github.com/nikcio/docker-sandboxing/compare/v1.1.1...v1.1.2) (2026-09-12)


### Bug Fixes

* **mixins:** allow CA revocation endpoints on port 80 too ([#71](https://github.com/nikcio/docker-sandboxing/issues/71)) ([52d6853](https://github.com/nikcio/docker-sandboxing/commit/52d685305c2f8b0ead34970b28e48102b13e1981))

## [1.1.1](https://github.com/nikcio/docker-sandboxing/compare/v1.1.0...v1.1.1) (2026-09-12)


### Bug Fixes

* **mixins:** allow CA certificate revocation endpoints in the base mixin ([#69](https://github.com/nikcio/docker-sandboxing/issues/69)) ([5eda5c2](https://github.com/nikcio/docker-sandboxing/commit/5eda5c249f31253c4aab1adbf1e0c7c5d9579167))

## [1.1.0](https://github.com/nikcio/docker-sandboxing/compare/v1.0.0...v1.1.0) (2026-09-10)


### Features

* **mixins:** add open-egress mixin (allow all outbound domains) ([#65](https://github.com/nikcio/docker-sandboxing/issues/65)) ([ece0f6c](https://github.com/nikcio/docker-sandboxing/commit/ece0f6c239e9b5162a10664460e1875b865e6138))
* **mixins:** add openapi-codegen mixin (Nikcio.OpenApiCodeGen tool + docs egress) ([#48](https://github.com/nikcio/docker-sandboxing/issues/48)) ([5361bc5](https://github.com/nikcio/docker-sandboxing/commit/5361bc5081630f246962fcc7fc634b6be30d4e9b))
* **mixins:** check-and-install toolchains so any mixin composes on any template ([#57](https://github.com/nikcio/docker-sandboxing/issues/57)) ([36d1a3e](https://github.com/nikcio/docker-sandboxing/commit/36d1a3e99780f9a0889bd17a737ff44d81d859bf))
* **mixins:** update opencode to the latest npm release at sandbox creation ([#67](https://github.com/nikcio/docker-sandboxing/issues/67)) ([b805925](https://github.com/nikcio/docker-sandboxing/commit/b80592564dc5c2a779b4431db358753a13433ba7))
* **templates:** add node-only template, kits, and example ([#56](https://github.com/nikcio/docker-sandboxing/issues/56)) ([d89e83c](https://github.com/nikcio/docker-sandboxing/commit/d89e83c1b47bff666ba845ff3df3fcbe74231848))


### Bug Fixes

* **mixins:** allow the hosts the browser and playwright installs download from ([#54](https://github.com/nikcio/docker-sandboxing/issues/54)) ([7615f6c](https://github.com/nikcio/docker-sandboxing/commit/7615f6c11b6ba2307d045a760e0e9d90e4080e10))
* **mixins:** close the env-guard's symlink and .env.* blind spots ([#63](https://github.com/nikcio/docker-sandboxing/issues/63)) ([c1eab2b](https://github.com/nikcio/docker-sandboxing/commit/c1eab2b3334882db0c040134ea4164d548d12820))
* **mixins:** harden the AGENTS.md rebuild against kits-section injection ([#60](https://github.com/nikcio/docker-sandboxing/issues/60)) ([9747568](https://github.com/nikcio/docker-sandboxing/commit/9747568c685f28b71f17b3da7d70845d6111c99c))
* **mixins:** interpolate MCP gateway config through jq, not a heredoc ([#61](https://github.com/nikcio/docker-sandboxing/issues/61)) ([b165a63](https://github.com/nikcio/docker-sandboxing/commit/b165a63887c44741a3e74a86f1f9e2fed1e73add))
* **mixins:** require --no-sandbox for Chrome headless in the agent note ([#68](https://github.com/nikcio/docker-sandboxing/issues/68)) ([1ea7459](https://github.com/nikcio/docker-sandboxing/commit/1ea745915e72a8ea3b8e12532416a68047907b7e))
* **scripts:** stop eval-ing constructed variable names in new-sandbox.sh ([#62](https://github.com/nikcio/docker-sandboxing/issues/62)) ([08e959d](https://github.com/nikcio/docker-sandboxing/commit/08e959dfca003757d44d0c144bf0c95fafc1616e))

## [1.0.0](https://github.com/nikcio/docker-sandboxing/compare/v0.6.0...v1.0.0) (2026-09-06)


### ⚠ BREAKING CHANGES

* **mixins:** kit sandboxes must now compose mixins/base, mixins/opencode-config, and mixins/opencode-entrypoint (previously mixins/base alone). Environment files listing only mixins/base get the entrypoint error on start; add the two new kit lines and recreate.

### Features

* add Go template, kits, and mixin ([#21](https://github.com/nikcio/docker-sandboxing/issues/21)) ([1724b70](https://github.com/nikcio/docker-sandboxing/commit/1724b7079f6fb877e858c130f6b3720a58db6771))
* add python + uv stack and rename node-dotnet dirs to match ([#11](https://github.com/nikcio/docker-sandboxing/issues/11)) ([b5b613c](https://github.com/nikcio/docker-sandboxing/commit/b5b613c90a9c7f030691d8e93d66920d1f210a5c))
* add Rust template, kits, and mixin ([#22](https://github.com/nikcio/docker-sandboxing/issues/22)) ([44c17f0](https://github.com/nikcio/docker-sandboxing/commit/44c17f0c39b8495d1b0d69b1988ecdd99e8fa9ac))
* **kit:** upgrade opencode to the newest release on sandbox start ([#35](https://github.com/nikcio/docker-sandboxing/issues/35)) ([6b64e10](https://github.com/nikcio/docker-sandboxing/commit/6b64e10e860e421392d61e863803f952d959916e))
* **mixins:** add browser, playwright, and sbx mixins ([#2](https://github.com/nikcio/docker-sandboxing/issues/2)) ([969830e](https://github.com/nikcio/docker-sandboxing/commit/969830ea34c109abbfa417cfce1198ce53823dba))
* **mixins:** add GitHub Copilot provider with mergeable provider configs ([#39](https://github.com/nikcio/docker-sandboxing/issues/39)) ([43ca303](https://github.com/nikcio/docker-sandboxing/commit/43ca303824791b6bb06c8381d92dd1b428599003))
* **mixins:** add omnium mixin (API egress + proxy-managed bearer token) ([#30](https://github.com/nikcio/docker-sandboxing/issues/30)) ([dc45350](https://github.com/nikcio/docker-sandboxing/commit/dc453501a58fdf21ce55d681e68a25d9edbfa6ca))
* **mixins:** add openapi-ts mixin (openapi-ts.dev docs egress) ([#27](https://github.com/nikcio/docker-sandboxing/issues/27)) ([06c8e86](https://github.com/nikcio/docker-sandboxing/commit/06c8e866cfdf70d743d5d7f62cd5bab6fdeb07c8))
* **mixins:** add shared base mixin owning the kit entrypoint runtime and config ([#36](https://github.com/nikcio/docker-sandboxing/issues/36)) ([75d14ea](https://github.com/nikcio/docker-sandboxing/commit/75d14ea9af119eb20264112d3badccb6f310e48b))
* **mixins:** add uniform mixin (docs egress + proxy-managed API key) ([#29](https://github.com/nikcio/docker-sandboxing/issues/29)) ([6204de6](https://github.com/nikcio/docker-sandboxing/commit/6204de6a931edcb09b13cfbd61ff02bd7e044390))
* **mixins:** allow python.org for agent docs lookups ([#18](https://github.com/nikcio/docker-sandboxing/issues/18)) ([a599120](https://github.com/nikcio/docker-sandboxing/commit/a599120c14d4cdaf5ddbe78704993dcab99a4513))
* **mixins:** hold back pnpm installs of packages younger than 24h ([#28](https://github.com/nikcio/docker-sandboxing/issues/28)) ([49d351f](https://github.com/nikcio/docker-sandboxing/commit/49d351fa86598fda8b07217046a30955cfa938be))
* **mixins:** make the default model come from the project opencode config ([#41](https://github.com/nikcio/docker-sandboxing/issues/41)) ([26d3428](https://github.com/nikcio/docker-sandboxing/commit/26d34284f08318addfe4afd24fed4d25477f4be5))
* **mixins:** split base mixin into pick-and-choose mixins ([#40](https://github.com/nikcio/docker-sandboxing/issues/40)) ([b8def6e](https://github.com/nikcio/docker-sandboxing/commit/b8def6e3ba468e4b870b60e723510a48fa755434))
* **scripts:** add sbx-env launcher with per-environment GitHub PAT ([#4](https://github.com/nikcio/docker-sandboxing/issues/4)) ([c18905b](https://github.com/nikcio/docker-sandboxing/commit/c18905ba47940b6c5ae9f97acf44191ea5eeed8d))
* **scripts:** drop the sbx-env launchers in favor of built-in sbx commands ([#7](https://github.com/nikcio/docker-sandboxing/issues/7)) ([595f1ab](https://github.com/nikcio/docker-sandboxing/commit/595f1ab0652f2031a4a0f6932195ee80b3333570))


### Bug Fixes

* **mixins:** allow aka.ms, dotnet-install.sh's primary link source ([#20](https://github.com/nikcio/docker-sandboxing/issues/20)) ([c7bdf23](https://github.com/nikcio/docker-sandboxing/commit/c7bdf233917fd62175cfd0de8f707332ad70d88a))
* **mixins:** allow astral.sh for in-sandbox uv updates ([#15](https://github.com/nikcio/docker-sandboxing/issues/15)) ([2f08858](https://github.com/nikcio/docker-sandboxing/commit/2f08858a1c6d132f6a7a12999232e0c3ab36c124))
* **mixins:** allow Docker Hub's CloudFront blob CDN ([#12](https://github.com/nikcio/docker-sandboxing/issues/12)) ([ebabea4](https://github.com/nikcio/docker-sandboxing/commit/ebabea41eb8a52ae6b3529d6d1ba419f0f24541e))
* **mixins:** allow iojs.org, nvm's io.js mirror ([#17](https://github.com/nikcio/docker-sandboxing/issues/17)) ([483245b](https://github.com/nikcio/docker-sandboxing/commit/483245b741d7feab314cbd5b9e66aa43a998a5ea))
* **mixins:** allow releases.astral.sh, the uv installer's redirect target ([#19](https://github.com/nikcio/docker-sandboxing/issues/19)) ([09cd2e1](https://github.com/nikcio/docker-sandboxing/commit/09cd2e1ac3757fa4022990cbd0b1d990e17a6d65))
* **mixins:** allow the .NET SDK download host on dotnet.microsoft.com ([#16](https://github.com/nikcio/docker-sandboxing/issues/16)) ([12a9bd3](https://github.com/nikcio/docker-sandboxing/commit/12a9bd31f640548dc9993c3d57bf5045f4e3f56c))


### Reverts

* **kit:** upgrade opencode to the newest release on sandbox start ([#38](https://github.com/nikcio/docker-sandboxing/issues/38)) ([ca2f7f3](https://github.com/nikcio/docker-sandboxing/commit/ca2f7f3e7d2001320fa532095971b012798f2098)), closes [#37](https://github.com/nikcio/docker-sandboxing/issues/37)

## [0.6.0](https://github.com/nikcio/docker-sandboxing/compare/v0.5.0...v0.6.0) (2026-09-05)


### Features

* add sandbox kit, template image and bootstrap scripts ([934bbc0](https://github.com/nikcio/docker-sandboxing/commit/934bbc0549d5469412b93ff083307e5217df56b6))
* **kit:** add startup hooks for apt cache and MCP gateway ([dae6914](https://github.com/nikcio/docker-sandboxing/commit/dae691467dcefc7141fe408cd93190443939b12d))
* **kit:** append mixin agent notes to AGENTS.md ([5666507](https://github.com/nikcio/docker-sandboxing/commit/566650730823014f3dd7ec37b243dd906f41cd4c))
* **kit:** make the workspace AGENTS.md authoritative from the kit ([4e1d68a](https://github.com/nikcio/docker-sandboxing/commit/4e1d68a7df3149cfe92b237d16be619ce53b12ad))
* **kit:** refuse sandboxes with .env files in the workspace ([b3e16b7](https://github.com/nikcio/docker-sandboxing/commit/b3e16b756991eac9ddef601c452d93f50641f7f6))
* **kit:** ship a permissive OpenCode config ([1c453cb](https://github.com/nikcio/docker-sandboxing/commit/1c453cb3a235c0cafb9d84ef9e4c0c9b1d020d5f))
* **kit:** split capabilities into composable mixins ([e4a0e7c](https://github.com/nikcio/docker-sandboxing/commit/e4a0e7c7cfa68fc99074cc11e8eac1039cdcb924))
* **mixins:** add GitHub CLI support ([d189a2c](https://github.com/nikcio/docker-sandboxing/commit/d189a2c843a49be54b9f0ba25b226628751fdd62))
* **mixins:** switch the Zeldoc model to zdev-2 ([27954dc](https://github.com/nikcio/docker-sandboxing/commit/27954dc4c8cbeca2912dc2fc26b9c8ce3077b9ba))
* **release:** add release-please and Docker Hub image publishing ([09e5d41](https://github.com/nikcio/docker-sandboxing/commit/09e5d415027d0e729a707d52dee9846191609eca))
* **scripts:** add the sbx-new launcher and register a profile alias ([1c6a5ce](https://github.com/nikcio/docker-sandboxing/commit/1c6a5cebab92be727a54bac83fe8df26ce51cc75))
* **scripts:** make sbx-new wizard-first ([815495c](https://github.com/nikcio/docker-sandboxing/commit/815495c2cead17037c23d9cc88428a6f5ec1609c))
* **scripts:** skip bootstrap secret registration when already stored ([aa08be1](https://github.com/nikcio/docker-sandboxing/commit/aa08be1b0a60415b6bde9e46c4ac7b9c47a95c4a))
* **template:** add the o PATH shim for relaunching opencode ([8261de6](https://github.com/nikcio/docker-sandboxing/commit/8261de6d769d232bb380913417a96c87725b3893))


### Bug Fixes

* **kit:** stop extending the built-in opencode kit ([801a3e4](https://github.com/nikcio/docker-sandboxing/commit/801a3e43930b682987ca09c6fc9cea76b4620d04))
* **mixins:** allow .NET certificate revocation endpoints ([8bcb63f](https://github.com/nikcio/docker-sandboxing/commit/8bcb63f33b375e69fb6461d7ede3cbc498ab9e40))
* **mixins:** allow-list the Zeldoc provider in the model config ([58fe298](https://github.com/nikcio/docker-sandboxing/commit/58fe2983628cbbc97db7b043bdf5669d937929df))
* **mixins:** send the Zeldoc key as a Basic auth header ([c5d3022](https://github.com/nikcio/docker-sandboxing/commit/c5d3022c01edb5091076d1ac0e1f1d679632d45f))

## Changelog

All notable changes to this project will be documented in this file.
