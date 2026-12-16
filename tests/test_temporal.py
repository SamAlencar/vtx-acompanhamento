"""Testes sintéticos do contrato temporal VTX-117."""
import unittest
from datetime import datetime, timezone

from gerador.temporal import ErroTemporal, alertas_temporais, validar_metadados


NOW = datetime(2026, 12, 14, 15, 0, tzinfo=timezone.utc)


def document(checks):
    return {"schema_version": 1, "checks": checks}


class TemporalContractTests(unittest.TestCase):
    def test_verificacao_recente_sem_expiracao_nao_gera_alerta_temporal(self):
        meta = validar_metadados(document([{
            "project_id": "demo", "connection_id": "repo",
            "checked_at": "2026-12-14T14:00:00Z", "expires_at": None,
            "source": "fixture-sintetica",
        }]))
        self.assertEqual(alertas_temporais("demo", "repo", meta, NOW), [])

    def test_verificacao_antiga_gera_alerta_de_48_h(self):
        meta = validar_metadados(document([{
            "project_id": "demo", "connection_id": "repo",
            "checked_at": "2026-12-11T14:59:59Z",
        }]))
        self.assertEqual(
            alertas_temporais("demo", "repo", meta, NOW),
            ["última verificação há mais de 48 h"],
        )

    def test_expiracao_dentro_de_30_dias_gera_alerta(self):
        meta = validar_metadados(document([{
            "project_id": "demo", "connection_id": "repo",
            "checked_at": "2026-12-14T14:00:00Z",
            "expires_at": "2027-01-10T15:00:00Z",
        }]))
        self.assertEqual(
            alertas_temporais("demo", "repo", meta, NOW),
            ["expira em até 30 dias"],
        )

    def test_sem_metadado_permanece_desconhecido(self):
        self.assertEqual(
            alertas_temporais("demo", "repo", {}, NOW),
            ["sem metadado temporal; verificação desconhecida"],
        )

    def test_timestamp_sem_fuso_e_rejeitado(self):
        with self.assertRaises(ErroTemporal):
            validar_metadados(document([{
                "project_id": "demo", "connection_id": "repo",
                "checked_at": "2026-12-14T14:00:00",
            }]))

    def test_duplicidade_e_rejeitada(self):
        item = {"project_id": "demo", "connection_id": "repo", "checked_at": "2026-12-14T14:00:00Z"}
        with self.assertRaises(ErroTemporal):
            validar_metadados(document([item, item]))

    def test_timestamp_futuro_nao_e_tratado_como_verificacao_valida(self):
        meta = validar_metadados(document([{
            "project_id": "demo", "connection_id": "repo",
            "checked_at": "2026-12-14T15:10:00Z",
        }]))
        self.assertEqual(
            alertas_temporais("demo", "repo", meta, NOW),
            ["timestamp de verificação no futuro; metadado inválido"],
        )

    def test_falha_declarada_gera_alerta_de_conexao_quebrada(self):
        meta = validar_metadados(document([{
            "project_id": "demo", "connection_id": "repo",
            "checked_at": "2026-12-14T14:00:00Z", "resultado": "falha",
        }]))
        self.assertEqual(
            alertas_temporais("demo", "repo", meta, NOW),
            ["conexão quebrada (falha declarada pela origem da observação)"],
        )

    def test_resultado_ok_recente_nao_gera_alerta(self):
        meta = validar_metadados(document([{
            "project_id": "demo", "connection_id": "repo",
            "checked_at": "2026-12-14T14:00:00Z", "resultado": "ok",
        }]))
        self.assertEqual(alertas_temporais("demo", "repo", meta, NOW), [])

    def test_resultado_invalido_e_rejeitado(self):
        with self.assertRaises(ErroTemporal):
            validar_metadados(document([{
                "project_id": "demo", "connection_id": "repo",
                "checked_at": "2026-12-14T14:00:00Z", "resultado": "saudavel",
            }]))

    def test_campos_extras_sao_rejeitados(self):
        with self.assertRaises(ErroTemporal):
            validar_metadados(document([{
                "project_id": "demo", "connection_id": "repo",
                "checked_at": "2026-12-14T14:00:00Z", "token": "nao-permitido",
            }]))


if __name__ == "__main__":
    unittest.main()
