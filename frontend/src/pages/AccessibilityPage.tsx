// Accessibility statement, following the GOV.UK sample statement structure
// for the Public Sector Bodies (Websites and Mobile Applications) (No. 2)
// Accessibility Regulations 2018. Open to everyone, signed in or not.
import Link from "@mui/material/Link";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import type { ReactNode } from "react";

import { PageLayout } from "../components/PageLayout";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

const PREPARED = "7 December 2026";
const NEXT_REVIEW = "7 December 2027";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Stack component="section" spacing={2}>
      <Typography variant="h5" component="h2">
        {title}
      </Typography>
      {children}
    </Stack>
  );
}

function SubSection({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Stack spacing={2}>
      <Typography variant="h6" component="h3">
        {title}
      </Typography>
      {children}
    </Stack>
  );
}

function Bullets({ items }: { items: ReactNode[] }) {
  return (
    <Typography component="ul" sx={{ pl: 3, my: 0, "& li": { mb: 1 } }}>
      {items.map((item, index) => (
        <li key={index}>{item}</li>
      ))}
    </Typography>
  );
}

function ExternalLink({ href, children }: { href: string; children: ReactNode }) {
  return <Link href={href}>{children}</Link>;
}

export function AccessibilityPage() {
  useDocumentTitle("Accessibility statement");
  return (
    <PageLayout maxWidth="md">
      <Stack spacing={4}>
        <Stack spacing={2}>
          <Typography variant="h4" component="h1">
            Accessibility statement for the Standard Change Register
          </Typography>
          <Typography>
            This accessibility statement applies to the Standard Change Register at{" "}
            <ExternalLink href="https://standard-change-register-latest.onrender.com">
              standard-change-register-latest.onrender.com
            </ExternalLink>
            , an internal tool for raising, classifying and reviewing production changes.
          </Typography>
          <Typography>
            This website is run by the Standard Change Register team. We want as many
            people as possible to be able to use it. For example, that means you should be
            able to:
          </Typography>
          <Bullets
            items={[
              "change colours, contrast levels and fonts using browser or device settings",
              "switch between light and dark mode with the Dark mode button, or have the website follow your device's setting",
              "zoom in up to 400% without the text spilling off the screen",
              "use the website on a screen as narrow as 320 pixels without scrolling sideways, except within wide tables",
              "navigate the whole website using just a keyboard, with a visible focus indicator and a Skip to main content link",
              "paste your password and sign in without solving a puzzle",
            ]}
          />
          <Typography>
            We have also made the text as simple as possible to understand.{" "}
            <ExternalLink href="https://mcmw.abilitynet.org.uk/">AbilityNet</ExternalLink>{" "}
            has advice on making your device easier to use if you have a disability.
          </Typography>
        </Stack>

        <Section title="How accessible this website is">
          <Typography>
            We have tested every page against WCAG 2.2 level AA in light and dark mode,
            and we are not aware of any failures. However:
          </Typography>
          <Bullets
            items={[
              "wide tables (the change request list, the review queue and the audit log) scroll sideways inside their own area on small screens, which WCAG allows for data tables",
              "date fields use your browser's own date picker, so how they look and are announced depends on your browser",
              "we have not yet tested the website with screen readers or speech recognition software, so you may find problems we do not know about",
            ]}
          />
        </Section>

        <Section title="Feedback and contact information">
          <Typography>
            If you need information on this website in a different format, or you find a
            problem, contact the Standard Change Register team through your organisation's
            IT service desk and say which page you were using and what happened. Please
            include &ldquo;Standard Change Register accessibility&rdquo; in your request
            so it reaches the right team.
          </Typography>
          <Typography>
            We&rsquo;ll consider your request and get back to you. You can still raise or
            review a change in the meantime: ask a colleague or your security reviewer to
            record it for you, and it will be audited under their name.
          </Typography>
        </Section>

        <Section title="Reporting accessibility problems with this website">
          <Typography>
            We&rsquo;re always looking to improve the accessibility of this website. If
            you find any problems not listed on this page or think we&rsquo;re not meeting
            accessibility requirements, contact us through the IT service desk as
            described above.
          </Typography>
        </Section>

        <Section title="Enforcement procedure">
          <Typography>
            The Equality and Human Rights Commission (EHRC) is responsible for enforcing
            the Public Sector Bodies (Websites and Mobile Applications) (No. 2)
            Accessibility Regulations 2018 (the &lsquo;accessibility regulations&rsquo;).
            If you&rsquo;re not happy with how we respond to your complaint,{" "}
            <ExternalLink href="https://www.equalityadvisoryservice.com/">
              contact the Equality Advisory and Support Service (EASS)
            </ExternalLink>
            .
          </Typography>
        </Section>

        <Section title="Technical information about this website’s accessibility">
          <Typography>
            The Standard Change Register team is committed to making its website
            accessible, in accordance with the Public Sector Bodies (Websites and Mobile
            Applications) (No. 2) Accessibility Regulations 2018.
          </Typography>
          <SubSection title="Compliance status">
            <Typography>
              This website is fully compliant with the{" "}
              <ExternalLink href="https://www.w3.org/TR/WCAG22/">
                Web Content Accessibility Guidelines version 2.2
              </ExternalLink>{" "}
              AA standard, based on the testing described below. It has not yet been
              audited independently or tested with assistive technology, so this will be
              confirmed when that testing is done.
            </Typography>
          </SubSection>
          <SubSection title="Non-accessible content">
            <Typography>
              We are not aware of any content that is not accessible.
            </Typography>
          </SubSection>
          <SubSection title="Disproportionate burden">
            <Typography>
              We are not claiming disproportionate burden for any content.
            </Typography>
          </SubSection>
          <SubSection title="Content that’s not within the scope of the accessibility regulations">
            <Typography>
              None. The CSV file downloaded from the audit log is plain data for use in a
              spreadsheet, with a header row.
            </Typography>
          </SubSection>
        </Section>

        <Section title="What we’re doing to improve accessibility">
          <Bullets
            items={[
              "running automated accessibility checks (axe) on every page in light and dark mode as part of every build, so a failure stops the change being released",
              "adding an automated keyboard-only test of raising a change",
              "testing with screen readers (NVDA on Windows and VoiceOver on macOS) and with speech recognition software",
              "asking for an independent accessibility audit before the service is used more widely",
            ]}
          />
        </Section>

        <Section title="Preparation of this accessibility statement">
          <Typography>
            This statement was prepared on {PREPARED}. It will be reviewed by{" "}
            {NEXT_REVIEW}, or sooner if the website changes significantly.
          </Typography>
          <Typography>
            This website was last tested on {PREPARED} by the Standard Change Register
            team. We tested every page, signed in as each role (engineer, security
            reviewer and admin), in light and dark mode, using:
          </Typography>
          <Bullets
            items={[
              "automated checks with axe-core against WCAG 2.0, 2.1 and 2.2 levels A and AA",
              "keyboard-only use of every page, including the forms, dialogs and navigation menu",
              "the page at 320 pixels wide and zoomed to 200% and 400%",
              "colour contrast calculations for every text and control colour in both modes",
            ]}
          />
        </Section>
      </Stack>
    </PageLayout>
  );
}
