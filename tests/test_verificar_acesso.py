import json
import unittest
from pathlib import Path

from gerador.verificar_acesso import Resposta, classificar, executar

ROOT = Path(__file__).resolve().parents[1]
PRODUCAO = "https://exemplo-interno.pages.dev"
PREVIEW = "https://abc123.exemplo-interno.pages.dev"


def resposta(status, location=None, corpo=b""):
    cabecalhos = {"location": location} if location else {}
    return Resposta(status=status, cabecalhos=cabecalhos, corpo=corpo)


def buscador(mapa):
    def buscar(url, timeout):
        return mapa[url]

    return buscar


PROTEGIDA = resposta(
    302, location="https://equipe-exemplo.cloudflareaccess.com/cdn-cgi/access/login"
)


class ClassificarTests(unittest.TestCase):
    def test_redirect_access_protege(self):
        self.assertEqual(
            classificar(PROTEGIDA), ("protegido", "redirecionamento_access")
        )

    def test_redirect_cdn_cgi_access_protege(self):
        self.assertEqual(
            classificar(resposta(302, location="/cdn-cgi/access/login")),
            ("protegido", "redirecionamento_access"),
        )

    def test_redirect_absoluto_caminho_access_host_qualquer_inconclusivo(self):
        for destino in (
            "https://host-qualquer.example.org/cdn-cgi/access/login",
            "//host-qualquer.example.org/cdn-cgi/access/login",
        ):
            with self.subTest(destino=destino):
                self.assertEqual(
                    classificar(resposta(302, location=destino)),
                    ("inconclusivo", "redirecionamento_inesperado"),
                )

    def test_redirect_inesperado_inconclusivo(self):
        self.assertEqual(
            classificar(resposta(302, location="https://exemplo.invalid/")),
            ("inconclusivo", "redirecionamento_inesperado"),
        )

    def test_conteudo_interface_expoe(self):
        corpo = "ACESSO RESTRITO · Projetos em movimento".encode()
        self.assertEqual(
            classificar(resposta(200, corpo=corpo)),
            ("exposto", "conteudo_da_interface_sem_login"),
        )

    def test_qualquer_200_expoe(self):
        self.assertEqual(
            classificar(resposta(200, corpo=b"<html>ola</html>")),
            ("exposto", "conteudo_sem_login"),
        )

    def test_login_200_inconclusivo(self):
        corpo = b"cloudflareaccess.com login"
        self.assertEqual(
            classificar(resposta(200, corpo=corpo)),
            ("inconclusivo", "pagina_de_login_sem_redirecionamento"),
        )

    def test_403_generico_inconclusivo(self):
        self.assertEqual(
            classificar(resposta(403, corpo=b"Forbidden")),
            ("inconclusivo", "bloqueio_sem_identificacao_access"),
        )

    def test_erro_rede_e_status_inesperado_inconclusivos(self):
        self.assertEqual(
            classificar(Resposta(erro="rede")), ("inconclusivo", "erro_de_rede")
        )
        self.assertEqual(
            classificar(resposta(404)), ("inconclusivo", "status_inesperado")
        )


class ExecutarTests(unittest.TestCase):
    def test_producao_e_preview_protegidos_aprova(self):
        codigo, relatorio = executar(
            PRODUCAO,
            PREVIEW,
            buscar_fn=buscador({PRODUCAO: PROTEGIDA, PREVIEW: PROTEGIDA}),
        )
        self.assertEqual(codigo, 0)
        self.assertEqual(relatorio["resultado"], "aprovado")
        self.assertEqual(
            [item["superficie"] for item in relatorio["superficies"]],
            ["producao", "preview"],
        )

    def test_preview_exposto_reprova(self):
        mapa = {PRODUCAO: PROTEGIDA, PREVIEW: resposta(200, corpo=b"conteudo")}
        codigo, relatorio = executar(PRODUCAO, PREVIEW, buscar_fn=buscador(mapa))
        self.assertEqual(codigo, 1)
        self.assertEqual(relatorio["resultado"], "exposto")

    def test_inconclusivo_nao_aprova(self):
        mapa = {PRODUCAO: PROTEGIDA, PREVIEW: Resposta(erro="rede")}
        codigo, relatorio = executar(PRODUCAO, PREVIEW, buscar_fn=buscador(mapa))
        self.assertEqual(codigo, 2)
        self.assertEqual(relatorio["resultado"], "inconclusivo")

    def test_saida_nao_ecoa_corpo_nem_url(self):
        corpo = "ACESSO RESTRITO segredo-sintetico".encode()
        mapa = {PRODUCAO: resposta(200, corpo=corpo), PREVIEW: PROTEGIDA}
        _, relatorio = executar(PRODUCAO, PREVIEW, buscar_fn=buscador(mapa))
        texto = json.dumps(relatorio)
        self.assertNotIn("segredo-sintetico", texto)
        self.assertNotIn("https://", texto)

    def test_entradas_invalidas_recusadas_sem_rede(self):
        def nunca(url, timeout):
            raise AssertionError("não deveria buscar")

        casos = [
            ("http://exemplo-interno.pages.dev", PREVIEW, None),
            ("https://usuario:senha@exemplo-interno.pages.dev", PREVIEW, None),
            ("https://exemplo.invalid", PREVIEW, None),
            (PRODUCAO, "https://outro.pages.dev", None),
            (PRODUCAO, "https://a.b.exemplo-interno.pages.dev", None),
            (PRODUCAO, PREVIEW + "?x=1", None),
            (PRODUCAO, PREVIEW, "https://exemplo-interno.pages.dev"),
            (PRODUCAO, PREVIEW, "https://interno.exemplo.invalid"),
            (PRODUCAO, "https://-invalido_.exemplo-interno.pages.dev", None),
            (PRODUCAO, PREVIEW, "https://equipe.cloudflareaccess.com"),
        ]
        for producao, preview, dominio in casos:
            with self.subTest(producao=producao, preview=preview, dominio=dominio):
                codigo, relatorio = executar(
                    producao, preview, dominio, buscar_fn=nunca
                )
                self.assertEqual(codigo, 2)
                self.assertEqual(relatorio["resultado"], "invalido")

    def test_dominio_opcional_protegido(self):
        dominio = "https://interno.dominio-real.com.br"
        mapa = {PRODUCAO: PROTEGIDA, PREVIEW: PROTEGIDA, dominio: PROTEGIDA}
        codigo, relatorio = executar(
            PRODUCAO, PREVIEW, dominio, buscar_fn=buscador(mapa)
        )
        self.assertEqual(codigo, 0)
        self.assertEqual(len(relatorio["superficies"]), 3)


class ContratoDocumentalTests(unittest.TestCase):
    def test_readme_documenta_teste_negativo(self):
        readme = (ROOT / "web" / "README.md").read_text(encoding="utf-8")
        self.assertIn("gerador.verificar_acesso", readme)
        self.assertIn("--producao", readme)
        self.assertIn("--preview", readme)
        self.assertIn("inconclusivo", readme)


if __name__ == "__main__":
    unittest.main()
