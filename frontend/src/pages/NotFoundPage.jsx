import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <div className="py-20 text-center">
      <p className="text-5xl font-bold text-violet-600">404</p>
      <p className="mt-3 text-slate-600">We couldn't find that page.</p>
      <Link to="/classes" className="mt-6 inline-block font-medium text-violet-600 hover:underline">
        Back to classes
      </Link>
    </div>
  );
}
