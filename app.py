from flask import Flask, request
from db import conectar

app = Flask(__name__)


@app.route("/")
def inicio():
    return {
        "mensagem": "API de Controle Financeiro funcionando!"
    }


# =========================
# CATEGORIAS
# =========================

@app.route("/categorias", methods=["GET"])
def listar_categorias():
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, nome, ativo
                FROM categorias
                ORDER BY id;
            """)
            categorias = cur.fetchall()

    return categorias, 200


@app.route("/categorias", methods=["POST"])
def cadastrar_categoria():
    dados = request.get_json()

    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO categorias (nome)
                VALUES (%s)
                RETURNING id, nome, ativo;
            """, (dados["nome"],))

            nova_categoria = cur.fetchone()
            conn.commit()

    return nova_categoria, 201


# =========================
# TRANSAÇÕES
# =========================

@app.route("/transacoes", methods=["GET"])
def listar_transacoes():
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 
                    transacoes.id,
                    transacoes.descricao,
                    transacoes.valor,
                    transacoes.tipo,
                    transacoes.categoria_id,
                    categorias.nome AS categoria,
                    transacoes.data_transacao,
                    transacoes.ativo
                FROM transacoes
                INNER JOIN categorias ON transacoes.categoria_id = categorias.id
                ORDER BY transacoes.data_transacao DESC;
            """)
            transacoes = cur.fetchall()

    return transacoes, 200


@app.route("/transacoes/<int:transacao_id>", methods=["GET"])
def buscar_transacao(transacao_id):
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 
                    transacoes.id,
                    transacoes.descricao,
                    transacoes.valor,
                    transacoes.tipo,
                    transacoes.categoria_id,
                    categorias.nome AS categoria,
                    transacoes.data_transacao,
                    transacoes.ativo
                FROM transacoes
                INNER JOIN categorias ON transacoes.categoria_id = categorias.id
                WHERE transacoes.id = %s;
            """, (transacao_id,))

            transacao = cur.fetchone()

    if transacao is None:
        return {"erro": "Transação não encontrada"}, 404

    return transacao, 200


@app.route("/transacoes", methods=["POST"])
def cadastrar_transacao():
    dados = request.get_json()

    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO transacoes (
                    descricao,
                    valor,
                    tipo,
                    categoria_id,
                    data_transacao
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id, descricao, valor, tipo, categoria_id, data_transacao, ativo;
            """, (
                dados["descricao"],
                dados["valor"],
                dados["tipo"],
                dados["categoria_id"],
                dados["data_transacao"]
            ))

            nova_transacao = cur.fetchone()
            conn.commit()

    return nova_transacao, 201


@app.route("/transacoes/<int:transacao_id>", methods=["PUT"])
def atualizar_transacao(transacao_id):
    dados = request.get_json()

    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE transacoes
                SET descricao = %s,
                    valor = %s,
                    tipo = %s,
                    categoria_id = %s,
                    data_transacao = %s
                WHERE id = %s
                RETURNING id, descricao, valor, tipo, categoria_id, data_transacao, ativo;
            """, (
                dados["descricao"],
                dados["valor"],
                dados["tipo"],
                dados["categoria_id"],
                dados["data_transacao"],
                transacao_id
            ))

            transacao_atualizada = cur.fetchone()
            conn.commit()

    if transacao_atualizada is None:
        return {"erro": "Transação não encontrada"}, 404

    return transacao_atualizada, 200


@app.route("/transacoes/<int:transacao_id>", methods=["PATCH"])
def atualizar_parcial_transacao(transacao_id):
    dados = request.get_json()

    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, descricao, valor, tipo, categoria_id, data_transacao, ativo
                FROM transacoes
                WHERE id = %s;
            """, (transacao_id,))

            transacao = cur.fetchone()

            if transacao is None:
                return {"erro": "Transação não encontrada"}, 404

            descricao = dados.get("descricao", transacao["descricao"])
            valor = dados.get("valor", transacao["valor"])
            tipo = dados.get("tipo", transacao["tipo"])
            categoria_id = dados.get("categoria_id", transacao["categoria_id"])
            data_transacao = dados.get("data_transacao", transacao["data_transacao"])
            ativo = dados.get("ativo", transacao["ativo"])

            cur.execute("""
                UPDATE transacoes
                SET descricao = %s,
                    valor = %s,
                    tipo = %s,
                    categoria_id = %s,
                    data_transacao = %s,
                    ativo = %s
                WHERE id = %s
                RETURNING id, descricao, valor, tipo, categoria_id, data_transacao, ativo;
            """, (
                descricao,
                valor,
                tipo,
                categoria_id,
                data_transacao,
                ativo,
                transacao_id
            ))

            transacao_atualizada = cur.fetchone()
            conn.commit()

    return transacao_atualizada, 200


@app.route("/transacoes/<int:transacao_id>", methods=["DELETE"])
def deletar_transacao(transacao_id):
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE transacoes
                SET ativo = FALSE
                WHERE id = %s
                RETURNING id, descricao, valor, tipo, ativo;
            """, (transacao_id,))

            transacao_desativada = cur.fetchone()
            conn.commit()

    if transacao_desativada is None:
        return {"erro": "Transação não encontrada"}, 404

    return {
        "mensagem": "Transação desativada com sucesso",
        "transacao": transacao_desativada
    }, 200


# =========================
# RELATÓRIOS
# =========================

@app.route("/relatorios/resumo", methods=["GET"])
def resumo_financeiro():
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    COALESCE(SUM(CASE WHEN tipo = 'receita' THEN valor ELSE 0 END), 0) AS total_receitas,
                    COALESCE(SUM(CASE WHEN tipo = 'despesa' THEN valor ELSE 0 END), 0) AS total_despesas,
                    COALESCE(SUM(CASE WHEN tipo = 'receita' THEN valor ELSE -valor END), 0) AS saldo
                FROM transacoes
                WHERE ativo = TRUE;
            """)

            resumo = cur.fetchone()

    return resumo, 200


@app.route("/relatorios/categorias", methods=["GET"])
def gastos_por_categoria():
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 
                    categorias.nome AS categoria,
                    SUM(transacoes.valor) AS total
                FROM transacoes
                INNER JOIN categorias ON transacoes.categoria_id = categorias.id
                WHERE transacoes.tipo = 'despesa'
                  AND transacoes.ativo = TRUE
                GROUP BY categorias.nome
                ORDER BY total DESC;
            """)

            relatorio = cur.fetchall()

    return relatorio, 200


if __name__ == "__main__":
    app.run(debug=True)