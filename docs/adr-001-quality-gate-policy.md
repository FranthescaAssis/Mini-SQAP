# ADR-001 · Política de Quality Gate — Domínio de Pagamento

**Status:** Aceito  
**Data:** 2024-11-30  
**Decisores:** Time SQA · CTO · Engineering Lead  

---

## Contexto

O incidente da Black Friday expôs ausência total de Quality Gates automatizados
no pipeline de CI/CD para o domínio de pagamento. Código foi mergeado e deployado
sem nenhuma verificação de cobertura de testes nos caminhos críticos de negócio,
resultando em despacho logístico sem confirmação financeira.

## Decisão

Implementar dois Quality Gates obrigatórios no pipeline GitHub Actions:

1. **QG-01:** Cobertura mínima de 95% no módulo `src/checkout` para qualquer PR.
2. **QG-02:** Testes de contrato garantindo que `DispatchService` exige
   `PaymentConfirmationToken` válido antes de autorizar despacho.

Ambos os gates são `required status checks` no Branch Protection Rule da branch
`main`, tornando merge fisicamente impossível sem aprovação.

## Consequências

**Positivas:**
- Change Failure Rate reduzido por bloqueio preventivo na origem (shift-left).
- Nenhum código que omita validação de saldo pode chegar a produção.
- Rastreabilidade: cada falha de gate gera artefato de evidência no Actions.

**Negativas / Trade-offs:**
- Aumento de ~2 min no tempo de pipeline por execução de testes com coverage.
- Desenvolvedores precisam escrever testes antes do merge (comportamento desejado).

## Alternativas Descartadas

- **Code review manual de pagamento:** Descartado. Humanos cometem erros sob pressão
  de prazo (exatamente o que aconteceu na Black Friday).
- **Cobertura global de 80%:** Insuficiente. Não garante que os caminhos críticos
  de pagamento foram cobertos — um arquivo utilitário pode inflar a métrica.
