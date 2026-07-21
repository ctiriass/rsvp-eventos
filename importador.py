from config import ARQUIVO_CONVIDADOS
from services.convidados import (
    adicionar_nova_lista,
    importar_substituindo_evento,
)
from services.eventos import obter_evento_ativo_id


def obter_id_evento_ativo() -> int:
    """
    Busca o ID do evento atualmente marcado como ativo no banco.
    """

    try:
        return obter_evento_ativo_id()
    except RuntimeError as erro:
        print(f"Erro: {erro}")
        raise SystemExit(1) from erro


def solicitar_opcao(
    evento_id: int,
) -> str:
    print(f"Evento ativo: {evento_id}")
    print(f"Planilha: {ARQUIVO_CONVIDADOS}\n")
    print("1 - Substituir a lista do evento atual")
    print("2 - Adicionar nova lista sem apagar a anterior")

    return input("Digite 1 ou 2: ").strip()


def confirmar_substituicao(
    evento_id: int,
) -> bool:
    mensagem = (
        "ATENÇÃO: isso apagará convidados, confirmações "
        "e participantes somente do evento "
        f"{evento_id}. "
        "Digite SIM para confirmar: "
    )

    resposta = input(mensagem).strip().upper()

    return resposta == "SIM"


def executar_substituicao(
    evento_id: int,
) -> None:
    if not confirmar_substituicao(evento_id):
        print("Operação cancelada.")
        return

    total = importar_substituindo_evento()

    print(
        "Importação concluída. "
        f"Total importado: {total}"
    )


def executar_adicao() -> None:
    total = adicionar_nova_lista()

    print(
        "Importação concluída. "
        f"Total adicionado: {total}"
    )


def main() -> None:
    evento_id = obter_id_evento_ativo()

    opcao = solicitar_opcao(evento_id)

    if opcao == "1":
        executar_substituicao(evento_id)
        return

    if opcao == "2":
        executar_adicao()
        return

    print("Opção inválida.")


if __name__ == "__main__":
    main()