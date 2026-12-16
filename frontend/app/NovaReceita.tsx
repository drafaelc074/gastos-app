
"use client";

import { FormEvent, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { useRouter } from "next/navigation";

type Frequencia = "semanal" | "mensal" | "anual";

export default function NovaReceita() {
  const router = useRouter();

  const [aberto, setAberto] = useState(false);
  const [descricao, setDescricao] = useState("");
  const [valor, setValor] = useState("");
  const [categoria, setCategoria] = useState("");
  const [data, setData] = useState("");
  const [salvando, setSalvando] = useState(false);

  // Configuracao de recorrencia
  const [recorrente, setRecorrente] = useState(false);
  const [frequencia, setFrequencia] =
    useState<Frequencia>("mensal");
  const [semDataFim, setSemDataFim] = useState(true);
  const [dataFim, setDataFim] = useState("");

  const [erro, setErro] = useState("");

  useEffect(() => {
    if (!aberto) return;

    const overflowAnterior = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    function fecharComEscape(event: KeyboardEvent) {
      if (event.key === "Escape" && !salvando) {
        setAberto(false);
      }
    }

    document.addEventListener("keydown", fecharComEscape);

    return () => {
      document.body.style.overflow = overflowAnterior;
      document.removeEventListener(
        "keydown",
        fecharComEscape
      );
    };
  }, [aberto, salvando]);

  function limparFormulario() {
    setDescricao("");
    setValor("");
    setCategoria("");
    setData("");
    setRecorrente(false);
    setFrequencia("mensal");
    setSemDataFim(true);
    setDataFim("");
    setErro("");
  }

  async function salvarReceita(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    if (salvando) return;

    setErro("");

    const valorNumerico = Number(
      valor.replace(",", ".")
    );

    if (!descricao.trim()) {
      setErro("Informe a descrição da receita.");
      return;
    }

    if (
      !Number.isFinite(valorNumerico) ||
      valorNumerico <= 0
    ) {
      setErro("Informe um valor válido.");
      return;
    }

    if (!categoria || !data) {
      setErro("Preencha todos os campos obrigatórios.");
      return;
    }

    if (recorrente && !semDataFim) {
      if (!dataFim || dataFim < data) {
        setErro(
          "A data de encerramento deve ser igual ou posterior à data inicial."
        );
        return;
      }
    }

    setSalvando(true);

    try {
      const endpoint = recorrente
        ? "/api/recorrencias"
        : "/api/receitas";

      const payload = recorrente
        ? {
            descricao: descricao.trim(),
            valor: valorNumerico,
            categoria,
            tipo: "receita",
            frequencia,
            data_inicio: data,
            data_fim: semDataFim ? null : dataFim,
          }
        : {
            descricao: descricao.trim(),
            valor: valorNumerico,
            categoria,
            data,
          };

      const response = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const resposta = await response
          .json()
          .catch(() => null);

        throw new Error(
          typeof resposta?.detail === "string"
            ? resposta.detail
            : "Falha ao cadastrar receita."
        );
      }

      const eraRecorrente = recorrente;

      limparFormulario();
      setAberto(false);

      router.refresh();

      if (eraRecorrente) {
        alert(
          "Receita recorrente cadastrada com sucesso! " +
          "Os lançamentos serão gerados automaticamente " +
          "nas datas programadas."
        );
      }
    } catch (error) {
      setErro(
        error instanceof Error
          ? error.message
          : "Não foi possível cadastrar a receita."
      );
    } finally {
      setSalvando(false);
    }
  }

  const modal = (
    <div
      className="fixed inset-0 z-[9999] flex items-center justify-center bg-slate-950/60 p-3 backdrop-blur-sm sm:p-6"
      onMouseDown={(event) => {
        if (
          event.target === event.currentTarget &&
          !salvando
        ) {
          setAberto(false);
        }
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-nova-receita"
        className="flex max-h-[calc(100dvh-1.5rem)] w-full max-w-lg flex-col overflow-hidden rounded-2xl bg-white text-slate-900 shadow-2xl sm:max-h-[calc(100dvh-3rem)]"
      >
        {/* Cabecalho do modal */}

        <div className="shrink-0 border-b border-slate-100 px-5 py-5 sm:px-7">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2
                id="titulo-nova-receita"
                className="text-2xl font-bold"
              >
                Nova receita
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                Cadastre uma entrada única ou recorrente.
              </p>
            </div>

            <button
              type="button"
              disabled={salvando}
              onClick={() => setAberto(false)}
              aria-label="Fechar"
              className="rounded-lg px-3 py-1 text-2xl text-slate-500 transition hover:bg-slate-100 disabled:opacity-50"
            >
              ×
            </button>
          </div>
        </div>

        {/* Formulario */}

        <form
          id="form-nova-receita"
          onSubmit={salvarReceita}
          className="min-h-0 flex-1 space-y-5 overflow-y-auto px-5 py-6 sm:px-7"
        >
          {erro && (
            <div
              role="alert"
              className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700"
            >
              {erro}
            </div>
          )}

          <div>
            <label
              htmlFor="receita-descricao"
              className="text-sm font-semibold"
            >
              Descrição
            </label>

            <input
              id="receita-descricao"
              required
              maxLength={255}
              value={descricao}
              onChange={(e) =>
                setDescricao(e.target.value)
              }
              className="mt-2 w-full rounded-xl border border-slate-300 p-3 outline-none focus:border-emerald-500"
              placeholder="Ex: Salário"
            />
          </div>

          <div>
            <label
              htmlFor="receita-valor"
              className="text-sm font-semibold"
            >
              Valor
            </label>

            <input
              id="receita-valor"
              required
              inputMode="decimal"
              value={valor}
              onChange={(e) =>
                setValor(e.target.value)
              }
              className="mt-2 w-full rounded-xl border border-slate-300 p-3 outline-none focus:border-emerald-500"
              placeholder="8500,00"
            />
          </div>

          <div>
            <label
              htmlFor="receita-categoria"
              className="text-sm font-semibold"
            >
              Categoria
            </label>

            <select
              id="receita-categoria"
              required
              value={categoria}
              onChange={(e) =>
                setCategoria(e.target.value)
              }
              className="mt-2 w-full rounded-xl border border-slate-300 bg-white p-3 outline-none focus:border-emerald-500"
            >
              <option value="">Selecione</option>
              <option>Salário</option>
              <option>Freelance</option>
              <option>Investimentos</option>
              <option>Benefícios</option>
              <option>Vendas</option>
              <option>Outros</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="receita-data"
              className="text-sm font-semibold"
            >
              {recorrente ? "Data inicial" : "Data"}
            </label>

            <input
              id="receita-data"
              required
              type="date"
              value={data}
              onChange={(e) =>
                setData(e.target.value)
              }
              className="mt-2 w-full rounded-xl border border-slate-300 p-3 outline-none focus:border-emerald-500"
            />
          </div>

          {/* Configuracao de recorrencia */}

          <div
            className={`rounded-2xl border p-4 transition ${
              recorrente
                ? "border-emerald-200 bg-emerald-50/60"
                : "border-slate-200 bg-slate-50"
            }`}
          >
            <label className="flex cursor-pointer items-center justify-between gap-4">
              <div>
                <span className="text-sm font-semibold text-slate-900">
                  Receita recorrente
                </span>

                <p className="mt-1 text-xs text-slate-500">
                  Repita este lançamento automaticamente.
                </p>
              </div>

              <input
                type="checkbox"
                checked={recorrente}
                onChange={(e) =>
                  setRecorrente(e.target.checked)
                }
                className="peer sr-only"
              />

              <span className="relative h-6 w-11 shrink-0 rounded-full bg-slate-300 transition peer-checked:bg-emerald-600 peer-focus-visible:ring-2 peer-focus-visible:ring-emerald-500 after:absolute after:left-1 after:top-1 after:h-4 after:w-4 after:rounded-full after:bg-white after:transition-transform peer-checked:after:translate-x-5" />
            </label>

            {recorrente && (
              <div className="mt-5 space-y-4 border-t border-emerald-100 pt-4">
                <div>
                  <label className="text-sm font-semibold">
                    Frequência
                  </label>

                  <div className="mt-2 grid grid-cols-3 gap-2">
                    {(
                      [
                        ["semanal", "Semanal"],
                        ["mensal", "Mensal"],
                        ["anual", "Anual"],
                      ] as const
                    ).map(([opcao, texto]) => (
                      <button
                        key={opcao}
                        type="button"
                        aria-pressed={frequencia === opcao}
                        onClick={() =>
                          setFrequencia(opcao)
                        }
                        className={`rounded-xl border px-2 py-3 text-sm font-medium transition ${
                          frequencia === opcao
                            ? "border-emerald-600 bg-emerald-600 text-white"
                            : "border-slate-200 bg-white text-slate-600 hover:border-emerald-400"
                        }`}
                      >
                        {texto}
                      </button>
                    ))}
                  </div>
                </div>

                <label className="flex cursor-pointer items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={semDataFim}
                    onChange={(e) =>
                      setSemDataFim(e.target.checked)
                    }
                    className="h-4 w-4 accent-emerald-600"
                  />

                  Sem data de encerramento
                </label>

                {!semDataFim && (
                  <div>
                    <label
                      htmlFor="receita-data-fim"
                      className="text-sm font-semibold"
                    >
                      Data de encerramento
                    </label>

                    <input
                      id="receita-data-fim"
                      type="date"
                      required
                      min={data}
                      value={dataFim}
                      onChange={(e) =>
                        setDataFim(e.target.value)
                      }
                      className="mt-2 w-full rounded-xl border border-slate-300 bg-white p-3 outline-none focus:border-emerald-500"
                    />
                  </div>
                )}

                <div className="rounded-xl bg-white/80 p-3 text-xs leading-relaxed text-emerald-800">
                  Os lançamentos serão gerados
                  automaticamente conforme a frequência
                  selecionada. Você poderá pausar a
                  recorrência posteriormente.
                </div>
              </div>
            )}
          </div>
        </form>

        {/* Rodape sempre visivel */}

        <div className="flex shrink-0 flex-col-reverse gap-3 border-t border-slate-100 bg-white px-5 py-4 sm:flex-row sm:justify-end sm:px-7">
          <button
            type="button"
            disabled={salvando}
            onClick={() => setAberto(false)}
            className="rounded-xl border border-slate-300 px-5 py-3 font-medium transition hover:bg-slate-50 disabled:opacity-50"
          >
            Cancelar
          </button>

          <button
            type="submit"
            form="form-nova-receita"
            disabled={salvando}
            className="rounded-xl bg-emerald-600 px-5 py-3 font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-50"
          >
            {salvando
              ? "Salvando..."
              : recorrente
                ? "Criar recorrência"
                : "Salvar receita"}
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <>
      <button
        type="button"
        onClick={() => setAberto(true)}
        className="rounded-xl bg-emerald-600 px-5 py-3 font-semibold text-white transition hover:bg-emerald-700"
      >
        + Nova receita
      </button>

      {aberto && createPortal(modal, document.body)}
    </>
  );
}
