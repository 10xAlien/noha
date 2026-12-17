import { MarketingNav } from "./site/controls";
import { LinkButton, Start } from "./site/kit";
import "./site/site.css";

export default function NotFound() {
  return (
    <div className="marketing">
      <MarketingNav />
      <main className="site-missing">
        <div aria-hidden="true" />
        <h1>Nothing here.</h1>
        <p>This page doesn’t exist, or it has moved.</p>
        <div className="site-actions">
          <LinkButton href="/site" primary icon="arrow-left">
            Back to home
          </LinkButton>
          <Start primary={false} />
        </div>
      </main>
    </div>
  );
}
