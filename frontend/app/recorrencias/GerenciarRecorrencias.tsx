"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
type Recorrencia = {
    id: number;
    descricao: string;
    valor: number;
    categoria: string;
    tipo: "receita" | "despesa";
    frequencia: "semanal" | "mensal" | "anual";
    data_inicio: string;
    data_fim: string | null;
    proxima_execucao: string;
    ativa: boolean;
};
type Filtro = "todas" | "receitas" | "despesas" | "ativas" | "pausadas" | "encerradas";
function formatarDinheiro(valor: number) {
    return new Intl.NumberFormat("pt-BR", {
        style: "currency",
        currency: "BRL",
    }).format(valor);
}
function formatarData(data: string) {
    return data.split("-").reverse().join("/");
}
function obterStatus(recorrencia: Recorrencia) {
    if (recorrencia.data_fim &&
        recorrencia.proxima_execucao > recorrencia.data_fim) {
        return "Encerrada";
    }
    return recorrencia.ativa ? "Ativa" : "Pausada";
}
function equivalenteMensal(recorrencia: Recorrencia) {
    switch (recorrencia.frequencia) {
        case "semanal":
            return recorrencia.valor * 52 / 12;
        case "anual":
            return recorrencia.valor / 12;
        default:
            return recorrencia.valor;
    }
}
export default function GerenciarRecorrencias() {
    const router = useRouter();
    const [recorrencias, setRecorrencias] = useState<Recorrencia[]>([]);
    const [carregando, setCarregando] = useState(true);
    const [erro, setErro] = useState("");
    const [filtro, setFiltro] = useState<Filtro>("todas");
    const [processando, setProcessando] = useState<number | null>(null);
    const [editando, setEditando] = useState<Recorrencia | null>(null);
    const [descricaoEdicao, setDescricaoEdicao] = useState("");
    const [valorEdicao, setValorEdicao] = useState("");
    const [categoriaEdicao, setCategoriaEdicao] = useState("");
    const [dataFimEdicao, setDataFimEdicao] = useState("");
    const [salvandoEdicao, setSalvandoEdicao] = useState(false);
    const [erroAcao, setErroAcao] = useState("");
    const [sucesso, setSucesso] = useState("");
    useEffect(() => {
        const controller = new AbortController();
        async function carregar() {
            try {
                setErro("");
                const response = await fetch("/api/recorrencias", {
                    cache: "no-store",
                    signal: controller.signal,
                });
                if (response.status === 401) {
                    router.replace("/login");
                    return;
                }
                if (!response.ok) {
                    throw new Error("Não foi possível carregar as recorrências.");
                }
                const dados = await response.json();
                setRecorrencias(dados);
            }
            catch (error) {
                if (controller.signal.aborted)
                    return;
                setErro(error instanceof Error
                    ? error.message
                    : "Erro ao carregar recorrências.");
            }
            finally {
                if (!controller.signal.aborted) {
                    setCarregando(false);
                }
            }
        }
        carregar();
        return () => controller.abort();
    }, [router]);
    function atualizarLista(atualizada: Recorrencia) {
        setRecorrencias((anteriores) => anteriores.map((item) => item.id === atualizada.id
            ? atualizada
            : item));
    }
    async function alterarStatus(recorrencia: Recorrencia) {
        if (processando !== null ||
            salvandoEdicao ||
            editando)
            return;
        const novaSituacao = !recorrencia.ativa;
        const mensagem = novaSituacao
            ? "Deseja reativar esta recorrência? Lançamentos pendentes poderão ser gerados automaticamente."
            : "Deseja pausar esta recorrência? Os lançamentos já registrados serão preservados.";
        if (!window.confirm(mensagem))
            return;
        setProcessando(recorrencia.id);
        setErroAcao("");
        setSucesso("");
        try {
            const response = await fetch(`/api/recorrencias/${recorrencia.id}/status`, {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    ativa: novaSituacao,
                }),
            });
            if (response.status === 401) {
                router.replace("/login");
                return;
            }
            const dados = await response.json();
            if (!response.ok) {
                throw new Error(typeof dados.detail === "string"
                    ? dados.detail
                    : "Não foi possível alterar o status.");
            }
            atualizarLista(dados);
            setSucesso(novaSituacao
                ? "Recorrência reativada com sucesso!"
                : "Recorrência pausada com sucesso!");
        }
        catch (error) {
            setErroAcao(error instanceof Error
                ? error.message
                : "Erro ao alterar recorrência.");
        }
        finally {
            setProcessando(null);
        }
    }
    function abrirEdicao(recorrencia: Recorrencia) {
        setErroAcao("");
        setSucesso("");
        setEditando(recorrencia);
        setDescricaoEdicao(recorrencia.descricao);
        setValorEdicao(String(recorrencia.valor).replace(".", ","));
        setCategoriaEdicao(recorrencia.categoria);
        setDataFimEdicao(recorrencia.data_fim ?? "");
    }
    function fecharEdicao() {
        if (salvandoEdicao)
            return;
        setEditando(null);
        setErroAcao("");
    }
    async function salvarEdicao(event: React.FormEvent<HTMLFormElement>) {
        event.preventDefault();
        if (!editando || salvandoEdicao)
            return;
        setErroAcao("");
        setSucesso("");
        const valorNumerico = Number(valorEdicao.replace(",", "."));
        if (!descricaoEdicao.trim() ||
            !categoriaEdicao.trim()) {
            setErroAcao("Preencha a descrição e a categoria.");
            return;
        }
        if (!Number.isFinite(valorNumerico) ||
            valorNumerico <= 0) {
            setErroAcao("Informe um valor válido.");
            return;
        }
        if (dataFimEdicao &&
            dataFimEdicao < editando.data_inicio) {
            setErroAcao("A data final não pode ser anterior à data inicial.");
            return;
        }
        setSalvandoEdicao(true);
        try {
            const response = await fetch(`/api/recorrencias/${editando.id}`, {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    descricao: descricaoEdicao.trim(),
                    valor: valorNumerico,
                    categoria: categoriaEdicao.trim(),
                    tipo: editando.tipo,
                    frequencia: editando.frequencia,
                    data_inicio: editando.data_inicio,
                    data_fim: dataFimEdicao || null,
                    ativa: editando.ativa,
                }),
            });
            if (response.status === 401) {
                router.replace("/login");
                return;
            }
            const dados = await response.json();
            if (!response.ok) {
                throw new Error(typeof dados.detail === "string"
                    ? dados.detail
                    : "Não foi possível salvar as alterações.");
            }
            atualizarLista(dados);
            setEditando(null);
            setSucesso("Recorrência atualizada com sucesso!");
        }
        catch (error) {
            setErroAcao(error instanceof Error
                ? error.message
                : "Erro ao editar recorrência.");
        }
        finally {
            setSalvandoEdicao(false);
        }
    }
    const ativas = recorrencias.filter((r) => obterStatus(r) === "Ativa");
    const receitasMensais = ativas
        .filter((r) => r.tipo === "receita")
        .reduce((total, r) => total + equivalenteMensal(r), 0);
    const despesasMensais = ativas
        .filter((r) => r.tipo === "despesa")
        .reduce((total, r) => total + equivalenteMensal(r), 0);
    const saldoMensal = receitasMensais - despesasMensais;
    const filtradas = recorrencias.filter((r) => {
        switch (filtro) {
            case "receitas":
                return r.tipo === "receita";
            case "despesas":
                return r.tipo === "despesa";
            case "ativas":
                return obterStatus(r) === "Ativa";
            case "pausadas":
                return obterStatus(r) === "Pausada";
            case "encerradas":
                return obterStatus(r) === "Encerrada";
            default:
                return true;
        }
    });
    const filtros: {
        valor: Filtro;
        texto: string;
    }[] = [
        { valor: "todas", texto: "Todas" },
        { valor: "receitas", texto: "Receitas" },
        { valor: "despesas", texto: "Despesas" },
        { valor: "ativas", texto: "Ativas" },
        { valor: "pausadas", texto: "Pausadas" },
        { valor: "encerradas", texto: "Encerradas" },
    ];
    if (carregando) {
        return (<div className="rounded-3xl border border-slate-200 bg-white p-10 text-center text-slate-500 shadow-sm">
        Carregando recorrências...
      </div>);
    }
    if (erro) {
        return (<div role="alert" className="rounded-3xl border border-rose-200 bg-rose-50 p-6 text-rose-700">
        {erro}

        <button type="button" onClick={() => window.location.reload()} className="ml-4 font-semibold underline">
          Tentar novamente
        </button>
      </div>);
    }
    return (<>
      {sucesso && (<div role="status" className="mb-5 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-medium text-emerald-700">
          {sucesso}
        </div>)}

      {erroAcao && !editando && (<div role="alert" className="mb-5 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          {erroAcao}
        </div>)}

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">

        <article className="rounded-3xl border border-emerald-100 bg-white/90 p-6 shadow-sm">
          <p className="text-sm font-medium text-slate-600">
            Receitas recorrentes
          </p>

          <p className="mt-5 break-words text-3xl font-extrabold text-emerald-700">
            {formatarDinheiro(receitasMensais)}
          </p>

          <p className="mt-3 text-xs text-slate-500">
            Equivalente mensal estimado
          </p>
        </article>

        <article className="rounded-3xl border border-rose-100 bg-white/90 p-6 shadow-sm">
          <p className="text-sm font-medium text-slate-600">
            Despesas recorrentes
          </p>

          <p className="mt-5 break-words text-3xl font-extrabold text-rose-600">
            {formatarDinheiro(despesasMensais)}
          </p>

          <p className="mt-3 text-xs text-slate-500">
            Equivalente mensal estimado
          </p>
        </article>

        <article className="rounded-3xl bg-gradient-to-br from-slate-900 via-slate-800 to-sky-950 p-6 text-white shadow-xl">
          <p className="text-sm font-medium text-slate-200">
            Saldo recorrente
          </p>

          <p className="mt-5 break-words text-3xl font-extrabold">
            {formatarDinheiro(saldoMensal)}
          </p>

          <p className="mt-3 text-xs text-slate-300">
            Equivalente mensal estimado
          </p>
        </article>

        <article className="rounded-3xl border border-teal-100 bg-white/90 p-6 shadow-sm">
          <p className="text-sm font-medium text-slate-600">
            Recorrências ativas
          </p>

          <p className="mt-5 text-3xl font-extrabold text-teal-700">
            {ativas.length}
          </p>

          <p className="mt-3 text-xs text-slate-500">
            De {recorrencias.length} cadastradas
          </p>
        </article>
      </section>

      <section className="mt-6 rounded-3xl border border-slate-200/80 bg-white/90 p-5 shadow-sm sm:p-7">

        <div className="mb-6">
          <p className="text-xs font-semibold uppercase tracking-widest text-teal-700">
            Gerenciamento
          </p>

          <h2 className="mt-1 text-xl font-bold text-slate-900">
            Lançamentos programados
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Consulte suas receitas e despesas automáticas.
          </p>
        </div>

        <div className="mb-6 flex flex-wrap gap-2">
          {filtros.map((item) => (<button key={item.valor} type="button" aria-pressed={filtro === item.valor} onClick={() => setFiltro(item.valor)} className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${filtro === item.valor
                ? "bg-teal-600 text-white"
                : "bg-slate-100 text-slate-600 hover:bg-slate-200"}`}>
              {item.texto}
            </button>))}
        </div>

        {filtradas.length === 0 ? (<div className="rounded-2xl bg-slate-50 p-10 text-center">
            <p className="text-lg font-semibold text-slate-700">
              Nenhuma recorrência encontrada
            </p>

            <p className="mt-2 text-sm text-slate-500">
              Cadastre novos lançamentos recorrentes pelo dashboard.
            </p>
          </div>) : (<div className="grid gap-4 lg:grid-cols-2">

            {filtradas.map((recorrencia) => {
                const status = obterStatus(recorrencia);
                const receita = recorrencia.tipo === "receita";
                return (<article key={recorrencia.id} className="rounded-2xl border border-slate-200 bg-white p-5 transition hover:shadow-md">
                  <div className="flex items-start justify-between gap-3">

                    <div className="flex min-w-0 items-start gap-3">
                      <div className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-xl font-bold ${receita
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-rose-50 text-rose-600"}`}>
                        {receita ? "+" : "−"}
                      </div>

                      <div className="min-w-0">
                        <h3 className="break-words font-bold text-slate-800">
                          {recorrencia.descricao}
                        </h3>

                        <p className="mt-1 text-xs capitalize text-slate-500">
                          {recorrencia.categoria} · {recorrencia.frequencia}
                        </p>
                      </div>
                    </div>

                    <span className={`rounded-full px-3 py-1 text-xs font-semibold ${status === "Ativa"
                        ? "bg-emerald-50 text-emerald-700"
                        : status === "Pausada"
                            ? "bg-amber-50 text-amber-700"
                            : "bg-slate-100 text-slate-500"}`}>
                      {status}
                    </span>
                  </div>

                  <p className={`mt-5 text-2xl font-extrabold ${receita
                        ? "text-emerald-700"
                        : "text-rose-600"}`}>
                    {receita ? "+" : "−"}{" "}
                    {formatarDinheiro(recorrencia.valor)}
                  </p>

                  <div className="mt-5 grid grid-cols-2 gap-4 border-t border-slate-100 pt-4">

                    <div>
                      <p className="text-xs text-slate-500">
                        Data inicial
                      </p>

                      <p className="mt-1 text-sm font-semibold">
                        {formatarData(recorrencia.data_inicio)}
                      </p>
                    </div>

                    <div>
                      <p className="text-xs text-slate-500">
                        Próximo lançamento
                      </p>

                      <p className="mt-1 text-sm font-semibold">
                        {status === "Ativa"
                        ? formatarData(recorrencia.proxima_execucao)
                        : "—"}
                      </p>
                    </div>

                    <div>
                      <p className="text-xs text-slate-500">
                        Encerramento
                      </p>

                      <p className="mt-1 text-sm font-semibold">
                        {recorrencia.data_fim
                        ? formatarData(recorrencia.data_fim)
                        : "Indeterminado"}
                      </p>
                    </div>

                    <div>
                      <p className="text-xs text-slate-500">
                        Frequência
                      </p>

                      <p className="mt-1 text-sm font-semibold capitalize">
                        {recorrencia.frequencia}
                      </p>
                    </div>
                  </div>

                    {status !== "Encerrada" && (<div className="mt-5 flex flex-wrap gap-3 border-t border-slate-100 pt-4">

    <button type="button" disabled={processando !== null ||
                            salvandoEdicao ||
                            editando !== null} onClick={() => abrirEdicao(recorrencia)} className="flex-1 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-100 disabled:opacity-50">
      Editar
    </button>

    <button type="button" disabled={processando !== null ||
                            salvandoEdicao ||
                            editando !== null} onClick={() => alterarStatus(recorrencia)} className={`flex-1 rounded-xl border px-4 py-3 text-sm font-semibold transition disabled:opacity-50 ${recorrencia.ativa
                            ? "border-amber-200 bg-amber-50 text-amber-700 hover:bg-amber-100"
                            : "border-emerald-200 bg-emerald-50 text-emerald-700 hover:bg-emerald-100"}`}>
      {processando === recorrencia.id
                            ? "Processando..."
                            : recorrencia.ativa
                                ? "Pausar"
                                : "Reativar"}
    </button>
  </div>)}

                    {status === "Encerrada" && (<div className="mt-5 rounded-xl bg-slate-50 p-3 text-center text-xs text-slate-500">
    Recorrência finalizada. Histórico preservado.
  </div>)}
                </article>);
            })}
          </div>)}
      </section>

        {editando && (<div className="fixed inset-0 z-[9999] flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm" onMouseDown={(event) => {
                if (event.target === event.currentTarget &&
                    !salvandoEdicao) {
                    fecharEdicao();
                }
            }}>
    <div role="dialog" aria-modal="true" aria-labelledby="titulo-editar-recorrencia" className="flex max-h-[90dvh] w-full max-w-lg flex-col overflow-hidden rounded-3xl bg-white shadow-2xl">
      <div className="shrink-0 border-b border-slate-100 p-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 id="titulo-editar-recorrencia" className="text-2xl font-bold text-slate-900">
              Editar recorrência
            </h2>

            <p className="mt-1 text-sm text-slate-500">
              Atualize seus lançamentos programados.
            </p>
          </div>

          <button type="button" disabled={salvandoEdicao} onClick={fecharEdicao} aria-label="Fechar" className="rounded-lg px-3 py-1 text-2xl text-slate-500 hover:bg-slate-100 disabled:opacity-50">
            ×
          </button>
        </div>
      </div>

      <form id="form-editar-recorrencia" onSubmit={salvarEdicao} className="min-h-0 flex-1 space-y-5 overflow-y-auto p-6">
        {erroAcao && (<div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
            {erroAcao}
          </div>)}

        <div>
          <label htmlFor="editar-descricao" className="text-sm font-semibold">
            Descrição
          </label>

          <input id="editar-descricao" required maxLength={255} value={descricaoEdicao} onChange={(e) => setDescricaoEdicao(e.target.value)} className="mt-2 w-full rounded-xl border border-slate-300 p-3 outline-none focus:border-teal-500"/>
        </div>

        <div>
          <label htmlFor="editar-valor" className="text-sm font-semibold">
            Valor
          </label>

          <input id="editar-valor" required inputMode="decimal" value={valorEdicao} onChange={(e) => setValorEdicao(e.target.value)} className="mt-2 w-full rounded-xl border border-slate-300 p-3 outline-none focus:border-teal-500"/>
        </div>

        <div>
          <label htmlFor="editar-categoria" className="text-sm font-semibold">
            Categoria
          </label>

          <input id="editar-categoria" required maxLength={100} value={categoriaEdicao} onChange={(e) => setCategoriaEdicao(e.target.value)} className="mt-2 w-full rounded-xl border border-slate-300 p-3 outline-none focus:border-teal-500"/>
        </div>

        <div>
          <label htmlFor="editar-data-fim" className="text-sm font-semibold">
            Data de encerramento
          </label>

          <input id="editar-data-fim" type="date" min={editando.data_inicio} value={dataFimEdicao} onChange={(e) => setDataFimEdicao(e.target.value)} className="mt-2 w-full rounded-xl border border-slate-300 p-3 outline-none focus:border-teal-500"/>

          <p className="mt-2 text-xs text-slate-500">
            Deixe em branco para manter a
            recorrência por tempo indeterminado.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-4 rounded-2xl bg-slate-50 p-4">
          <div>
            <p className="text-xs text-slate-500">
              Data inicial
            </p>

            <p className="mt-1 text-sm font-semibold">
              {formatarData(editando.data_inicio)}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-500">
              Frequência
            </p>

            <p className="mt-1 text-sm font-semibold capitalize">
              {editando.frequencia}
            </p>
          </div>
        </div>

        <div className="rounded-xl border border-teal-100 bg-teal-50 p-4 text-xs leading-relaxed text-teal-800">
          As alterações serão aplicadas somente aos
          lançamentos ainda não gerados.
          O histórico financeiro será preservado.
        </div>
      </form>

      <div className="flex shrink-0 flex-col-reverse gap-3 border-t border-slate-100 p-5 sm:flex-row sm:justify-end">
        <button type="button" disabled={salvandoEdicao} onClick={fecharEdicao} className="rounded-xl border border-slate-300 px-5 py-3 font-medium hover:bg-slate-50 disabled:opacity-50">
          Cancelar
        </button>

        <button type="submit" form="form-editar-recorrencia" disabled={salvandoEdicao} className="rounded-xl bg-teal-600 px-5 py-3 font-semibold text-white transition hover:bg-teal-700 disabled:opacity-50">
          {salvandoEdicao
                ? "Salvando..."
                : "Salvar alterações"}
        </button>
      </div>
    </div>
  </div>)}

    </>);
}
