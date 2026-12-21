import { Start } from "./site/kit";
import { Masthead } from "./site/Site";

export default function NotFound() {
  return (
    <div className="marketing">
      <Masthead />
      <main className="missing theme-dark" id="main">
        <div className="wrap">
          <p className="kicker mono">404</p>
          <h1 className="missing__title">Nothing here.</h1>
          <p className="missing__lede">This page doesn’t exist, or it has moved.</p>
          <div className="actions">
            <a className="button button--primary" href="/site">
              Back to home
            </a>
            <Start primary={false} />
          </div>
        </div>
      </main>
    </div>
  );
}
