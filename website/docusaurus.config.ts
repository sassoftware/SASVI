import type * as Preset from "@docusaurus/preset-classic";
import type { Config } from "@docusaurus/types";

import { themes as prismThemes } from "prism-react-renderer";

// The public repository name under github.com/sassoftware. Every URL below is
// derived from it, so a rename is a one-line change.
const projectName = "SASVI";
const repoUrl = `https://github.com/sassoftware/${projectName}`;

const config: Config = {
  title: `${projectName} Documentation`,
  favicon: "https://raw.githubusercontent.com/sassoftware/.github/refs/heads/main/assets/sas.png",

  // Set the production url of your site here
  url: "https://sassoftware.github.io",
  // Set the /<baseUrl>/ pathname under which your site is served
  // For GitHub pages deployment, it is often '/<projectName>/'
  baseUrl: `/${projectName}/`,

  // GitHub pages deployment config.
  // If you aren't using GitHub pages, you don't need these.
  organizationName: "sassoftware", // Usually your GitHub org/user name.
  projectName, // Usually your repo name.

  onBrokenLinks: "throw",
  onBrokenAnchors: "throw",
  trailingSlash: true,

  // Even if you don't use internationalization, you can use this field to set
  // useful metadata like html lang. For example, if your site is Chinese, you
  // may want to replace "en" with "zh-Hans".
  i18n: {
    defaultLocale: "en",
    locales: ["en"],
  },

  // Read by src/components/RepoLink to link from a page to a file in the repo.
  customFields: {
    repoUrl,
  },

  presets: [
    [
      "classic",
      {
        docs: {
          routeBasePath: "/",
          sidebarPath: "./sidebars.ts",
          // Remove this to remove the "edit this page" links.
          editUrl: `${repoUrl}/tree/main/website/`,
          // Keep internal maintainer/dev-mechanics pages
          // out of the public site. They live in the repo for contributors but
          // reveal the dev->main promote internals and the internal-path list,
          // so they must not be published.
          exclude: [
            "Contributing/Branching-Workflow.md",
            "Contributing/CLI-Planning.md",
            "Contributing/Upstream-Spec-Issues.md",
          ],
        },
        blog: false,
        theme: {
          customCss: ["./src/css/custom.css"],
        },
      } satisfies Preset.Options,
    ],
  ],

  themeConfig: {
    announcementBar: {
      id: "beta",
      content: `sasvi is in beta: a 0.x minor release may change public API. Pin with <code>sasvi~=0.1.0</code> and <a href="${repoUrl}/issues">report issues on GitHub</a>.`,
      isCloseable: true,
    },
    docs: {
      sidebar: {
        hideable: true,
      },
    },
    navbar: {
      title: `${projectName} Documentation`,
      logo: {
        alt: "SAS",
        src: "https://raw.githubusercontent.com/sassoftware/.github/refs/heads/main/assets/sas.png",
      },
      items: [
        {
          href: repoUrl,
          className: "header-github-link",
          title: "GitHub repository",
          position: "right",
        },
      ],
    },
    footer: {
      style: "dark",
      links: [
        {
          title: "Support",
          items: [
            {
              label: "GitHub Repository",
              href: repoUrl,
            },
          ],
        },
      ],
      copyright: `Copyright © ${new Date().getFullYear()}, SAS Institute Inc., Cary, NC, USA. All Rights Reserved. Built with Docusaurus.`,
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.dracula,
      additionalLanguages: ["bash", "json"],
    },
  } satisfies Preset.ThemeConfig,

  markdown: {
    mermaid: true,
    hooks: {
      onBrokenMarkdownLinks: "throw",
    },
  },

  themes: [
    [
      "@easyops-cn/docusaurus-search-local",
      {
        docsRouteBasePath: "/",
        indexBlog: false,
        explicitSearchResultPath: true,
        hashed: true,
        highlightSearchTermsOnTargetPage: true,
      },
    ],
    "@docusaurus/theme-mermaid",
  ],
};

export default config;
