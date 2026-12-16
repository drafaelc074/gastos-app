
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import Link from "next/link";

import { BACKEND_URL } from "@/lib/backend";
import UsuarioLogado from "../UsuarioLogado";
import GerenciarRecorrencias from "./GerenciarRecorrencias";

export const metadata = {
  title: "Recorrências | Gastos App",
};

export default async function RecorrenciasPage() {
  const cookieStore = await cookies();
  const token = cookieStore.get("access_token")?.value;

  if (!token) {
    redirect("/login");
  }

  const response = await fetch(`${BACKEND_URL}/me`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
    cache: "no-store",
  });

  if (response.status === 401) {
    redirect("/login");
  }

  if (!response.ok) {
    throw new Error("Erro ao buscar usuário");
  }

  const usuario = await response.json();

  return (
    <main className="min-h-screen bg-[#f4f8fc] text-slate-900">
      <div
        className="pointer-events-none fixed inset-0 overflow-hidden"
        aria-hidden="true"
      >
        <div className="absolute -left-28 -top-40 h-96 w-96 rounded-full bg-sky-200/40 blur-3xl" />

        <div className="absolute -right-24 top-32 h-[30rem] w-[30rem] rounded-full bg-teal-100/50 blur-3xl" />

        <div className="absolute bottom-0 left-1/3 h-96 w-96 rounded-full bg-indigo-100/40 blur-3xl" />
      </div>

      <div className="relative mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8 lg:py-10">
        <header className="mb-8 flex flex-col gap-6 rounded-3xl border border-white/80 bg-white/80 p-5 shadow-sm backdrop-blur-xl sm:p-7 lg:flex-row lg:items-center lg:justify-between">

          <div className="flex items-center gap-4">
            <div
              className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-sky-600 to-teal-500 text-2xl font-bold text-white shadow-lg shadow-sky-500/20"
              aria-hidden="true"
            >
              ↻
            </div>

            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.22em] text-teal-700">
                Planejamento financeiro
              </p>

              <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
                Recorrências
              </h1>

              <p className="mt-1 text-sm text-slate-500">
                Gerencie seus lançamentos automáticos.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <UsuarioLogado usuario={usuario} />

            <Link
              href="/"
              className="rounded-xl border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-100"
            >
              ← Voltar ao dashboard
            </Link>
          </div>
        </header>

        <GerenciarRecorrencias />
      </div>
    </main>
  );
}
