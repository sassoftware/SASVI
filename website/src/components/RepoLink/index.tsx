// Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0
import Link from "@docusaurus/Link";
import useDocusaurusContext from "@docusaurus/useDocusaurusContext";
import type { ReactNode } from "react";

type Props = {
  path: string;
  children: ReactNode;
};

export default function RepoLink({ path, children }: Props) {
  const { siteConfig } = useDocusaurusContext();
  const repoUrl = siteConfig.customFields?.repoUrl as string | undefined;
  const href = repoUrl ? `${repoUrl}/blob/main/${path}` : path;

  return <Link href={href}>{children}</Link>;
}
