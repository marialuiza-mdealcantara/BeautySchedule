/**
 * Camada de Comunicação HTTP do Frontend com a API FastAPI do BeautySchedule.
 */

const ApiClient = (() => {
    let csrfToken = "";
    let aoExpirarSessao = null;

    async function request(path, options = {}) {
        const config = {
            ...options,
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                ...(csrfToken ? { "X-CSRF-Token": csrfToken } : {}),
                ...(options.headers || {}),
            },
        };

        const response = await fetch(path, config);
        let data = null;
        try {
            data = await response.json();
        } catch (_err) {
            data = null;
        }

        if (!response.ok) {
            let errorMessage = "Ocorreu um erro ao processar a solicitação.";
            if (data) {
                if (typeof data.mensagem === "string") {
                    errorMessage = data.mensagem;
                } else if (typeof data.detail === "string") {
                    errorMessage = data.detail;
                } else if (Array.isArray(data.detail) && data.detail.length > 0) {
                    errorMessage = data.detail
                        .map((item) => item.msg || JSON.stringify(item))
                        .join(" | ");
                }
            }
            if (response.status === 401 && path !== "/api/auth/login" && aoExpirarSessao) {
                aoExpirarSessao(errorMessage);
            }
            const erro = new Error(errorMessage);
            erro.status = response.status;
            throw erro;
        }

        return data;
    }

    function buildQuery(params = {}) {
        const searchParams = new URLSearchParams();
        Object.entries(params).forEach(([key, value]) => {
            if (value !== undefined && value !== null && value !== "") {
                searchParams.append(key, String(value));
            }
        });
        const qs = searchParams.toString();
        return qs ? `?${qs}` : "";
    }

    async function guardarSessao(promessa) {
        const sessao = await promessa;
        csrfToken = sessao.csrf_token;
        return sessao;
    }

    return {
        // Autenticação e sessão
        login: (email, senha) =>
            guardarSessao(
                request("/api/auth/login", {
                    method: "POST",
                    body: JSON.stringify({ email, senha }),
                })
            ),
        usuarioAtual: () => guardarSessao(request("/api/auth/me")),
        logout: () => request("/api/auth/logout", { method: "POST" }),
        definirAoExpirarSessao: (callback) => {
            aoExpirarSessao = callback;
        },

        // Salão e Expediente
        obterSalaoAtual: () => request("/api/salao"),

        // Clientes
        listarClientes: (filtros = {}) =>
            request(`/api/clientes${buildQuery(filtros)}`),
        obterCliente: (id) => request(`/api/clientes/${id}`),
        historicoCliente: (id) => request(`/api/clientes/${id}/agendamentos`),
        criarCliente: (payload) =>
            request("/api/clientes", {
                method: "POST",
                body: JSON.stringify(payload),
            }),
        editarCliente: (id, payload) =>
            request(`/api/clientes/${id}`, {
                method: "PUT",
                body: JSON.stringify(payload),
            }),
        inativarCliente: (id) =>
            request(`/api/clientes/${id}/inativar`, { method: "PATCH" }),
        reativarCliente: (id) =>
            request(`/api/clientes/${id}/reativar`, { method: "PATCH" }),

        // Serviços
        listarServicos: (filtros = {}) =>
            request(`/api/servicos${buildQuery(filtros)}`),
        obterServico: (id) => request(`/api/servicos/${id}`),
        criarServico: (payload) =>
            request("/api/servicos", {
                method: "POST",
                body: JSON.stringify(payload),
            }),
        editarServico: (id, payload) =>
            request(`/api/servicos/${id}`, {
                method: "PUT",
                body: JSON.stringify(payload),
            }),
        inativarServico: (id) =>
            request(`/api/servicos/${id}/inativar`, { method: "PATCH" }),
        reativarServico: (id) =>
            request(`/api/servicos/${id}/reativar`, { method: "PATCH" }),

        // Agendamentos e Agenda
        listarAgendamentos: (filtros = {}) =>
            request(`/api/agendamentos${buildQuery(filtros)}`),
        obterAgendamento: (id) => request(`/api/agendamentos/${id}`),
        criarAgendamento: (payload) =>
            request("/api/agendamentos", {
                method: "POST",
                body: JSON.stringify(payload),
            }),
        reagendarAgendamento: (id, payload) =>
            request(`/api/agendamentos/${id}/reagendar`, {
                method: "PUT",
                body: JSON.stringify(payload),
            }),
        cancelarAgendamento: (id, motivo = "") =>
            request(`/api/agendamentos/${id}/cancelar${buildQuery({ motivo })}`, {
                method: "PATCH",
            }),
        atualizarStatusAgendamento: (id, status, observacoes = null) =>
            request(`/api/agendamentos/${id}/status`, {
                method: "PATCH",
                body: JSON.stringify({ status, observacoes }),
            }),
        consultarAgendaDia: (data) =>
            request(`/api/agenda${buildQuery({ data })}`),

        // Relatórios
        obterRelatorioResumo: (filtros = {}) =>
            request(`/api/relatorios/resumo${buildQuery(filtros)}`),
    };
})();
