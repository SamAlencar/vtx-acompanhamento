// Recorte mínimo da fila de decisões por projeto (VTX-306).
// Reusa a ordenação e a validação da VTX-092; não cria outro contrato.
import { ordenarFila } from "./aprovacoes-logica.js";

export function pendentesDoProjeto(fila, projeto) {
  if (!Array.isArray(fila)) throw new Error("Fila de decisões inválida.");
  if (typeof projeto !== "string" || !projeto.trim()) return [];
  return ordenarFila(fila).filter((item) =>
    item.estado === "aguardando" && item.projeto === projeto);
}
