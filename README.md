# ShopFast · SQA Command Center

> **Software Quality Assurance Plan (SQAP) — IEEE Std 730-2014**  
> Classificação: `CONFIDENCIAL — Uso Interno` | Versão: `1.0.0` | Status: `ATIVO`

---

## CONTEXTO DO INCIDENTE

Durante a Black Friday, a plataforma ShopFast apresentou uma falha crítica de processo: o fluxo de aplicação do cupom (`BLACK50`) foi implementado sem validação de saldo no gateway de pagamento.

O sistema concedeu 50% de desconto e autorizou o despacho logístico **antes da confirmação financeira**, resultando no envio de produtos sem cobertura de receita.

**Causa-raiz:** ausência de Quality Gate automatizado entre os estágios de CI/CD e inexistência de regras de aceite vinculadas ao pilar **Adequação Funcional (ISO/IEC 25010)**.

---

## SEÇÃO A — POLÍTICA DO QUALITY GATE (IEEE 730 · Enforcement)

> _"Um Quality Gate sem mecanismo de bloqueio automatizado não é SQA, é apenas intenção."_

---

### REGRA QG-01 — Cobertura Mínima em Caminhos Críticos de Checkout

```yaml
# .github/workflows/quality-gate.yml  (fragmento)
- name: QG-01 · Checkout Critical Coverage
  run: |
    pytest --cov=src/checkout --cov-fail-under=95            --cov-report=xml
    # EXIT CODE ≠ 0 → pipeline BLOQUEADA, merge NEGADO automaticamente
```

**Definição:**  
Nenhum Pull Request que altere o domínio `checkout` poderá ser mergeado na branch `main` com cobertura inferior a **95%**.

**Mecanismo de Enforcement:**  
Branch Protection Rule (`Require status checks to pass`) vinculada ao job `QG-01`, tornando o merge tecnicamente impossível sem aprovação do gate.

**Baseline ISO 25010:**  
_Adequação Funcional > Completude Funcional_ — toda funcionalidade crítica deve possuir comportamento verificável automaticamente.

---

### REGRA QG-02 — Proibição de Despacho Sem Validação Financeira

```yaml
# .github/workflows/quality-gate.yml  (fragmento)
- name: QG-02 · Dispatch Requires Payment Validation
  run: |
    pytest tests/contract/test_dispatch_requires_payment_token.py            --strict-markers --tb=short
    # Falha → pipeline abortada antes do deploy
```

**Definição:**  
O processo de despacho logístico só pode ser executado após validação financeira bem-sucedida.

**Mecanismo de Enforcement:**  
Testes de contrato garantem que qualquer tentativa de execução sem validação seja bloqueada ainda no pipeline.  
Jobs de deploy dependem explicitamente do sucesso do `QG-02`.

**Baseline ISO 25010:**  
_Segurança > Integridade_ — consistência obrigatória entre estados financeiro e logístico.

---

### Impacto Preventivo

- QG-01 exigiria cobertura do fluxo: `cupom → validação de saldo → rejeição`
- QG-02 impediria execução de despacho sem validação financeira

**Resultado:** o defeito da Black Friday não teria sido promovido para produção.

---

## SEÇÃO B — GESTÃO DE RISCO

### Matriz Probabilidade × Impacto

| ID   | Tipo                   | Risco                          | Probabilidade |    Impacto     | Score  | Resposta               |
| ---- | ---------------------- | ------------------------------ | :-----------: | :------------: | :----: | ---------------------- |
| R-01 | Transaction Integrity  | Cupom sem validação de saldo   |  🔴 Alta (3)  | 🔴 Crítico (4) | **12** | QG-01 + QG-02          |
| R-02 | Process Failure        | Deploy sem testes de pagamento |  🔴 Alta (3)  | 🔴 Crítico (4) | **12** | Branch Protection      |
| R-03 | Architectural Coupling | Desconto acoplado ao despacho  | 🟡 Média (2)  | 🔴 Crítico (4) | **8**  | Refatoração Clean Code |

> Score = Probabilidade × Impacto  
> ≥10: Crítico | 6–9: Alto | 3–5: Médio | ≤2: Baixo

---

### Análise Executiva

O incidente (R-01) materializou-se devido à ausência de controles preventivos no pipeline de entrega. A organização operava sob um modelo reativo (SQC), onde validações eram tardias e dependentes de intervenção manual.

A introdução de Quality Gates automatizados desloca a validação para o ponto de origem (Pull Request), tornando impossível a promoção de código inconsistente. Essa abordagem reduz diretamente o **Change Failure Rate (DORA)** ao eliminar falhas antes de atingirem produção.

---

## ARQUITETURA DA SOLUÇÃO

A implementação segue princípios de **Clean Code**, com separação explícita de responsabilidades:

- `CouponPolicy` → regras de validação de cupom
- `BalanceValidator` → validação de saldo
- `CheckoutService` → orquestração do fluxo

---

## ESTRATÉGIA DE TESTES

- **Testes Unitários**
  - Validação de cupom
  - Cálculo de desconto
  - Rejeição por saldo insuficiente

- **Testes de Contrato**
  - Bloqueio de despacho sem validação financeira

---

## PIPELINE DE QUALIDADE

O GitHub Actions atua como mecanismo de enforcement:

- Execução automática a cada push/pull request
- Validação de cobertura mínima
- Execução de contract tests
- Bloqueio de merge em caso de falha

---

## CONCLUSÃO

A falha da Black Friday evidenciou um problema de processo, não de implementação.

Este SQAP estabelece uma abordagem preventiva (SQA), onde a qualidade é garantida por governança, automação e bloqueio técnico, impedindo que inconsistências de negócio atinjam produção.

---

_Documento mantido pelo time de SQA. Alterações requerem aprovação de revisores com role `sqa-architect`._  
_Referências: IEEE 730-2014 · ISO/IEC 25010 · DORA Metrics_
