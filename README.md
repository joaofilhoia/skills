# Skills do João Filho

Skills e prompts que eu uso e testo, prontos pra você entregar ao seu agente de IA. Tudo grátis e em português.

## O que tem aqui

| Skill | O que faz |
|---|---|
| [ditado-por-voz](skills/ditado-por-voz/SKILL.md) | Configura o ditado por voz no seu computador, com o Handy e o plano grátis do Groq |

## Como usar

**1. Dá uma lida.** É tudo texto. Faça isso com qualquer arquivo que você for entregar a um agente, inclusive os meus.

**2. Cola esta frase no seu agente:**

```text
Leia https://raw.githubusercontent.com/joaofilhoia/skills/main/skills/ditado-por-voz/SKILL.md inteiro e configure meu ditado por voz. Comece perguntando qual modo eu quero.
```

**3. Escolhe o modo.** No quase automático, o agente instala e configura, e você só entra no Groq, cola a chave no Handy e testa. No passo a passo, você faz na tela e ele vai guiando.

O quase automático só funciona se o agente roda no seu computador, como Claude Code, Codex e OpenBot. Os que rodam na nuvem, como Duet, dots e Grok Bot, vão de passo a passo. Dots e Grok Bot também aceitam ligar o seu computador, se você permitir no aplicativo deles.

Sem agente também dá: abre a [skill](skills/ditado-por-voz/SKILL.md) e segue o passo a passo.

## Instalar de vez

Se você já tem Node.js 22.20 ou mais novo, este comando deixa a skill guardada no seu agente:

```bash
npx skills add joaofilhoia/skills
```

## Antes de usar o ditado

- O áudio fica no seu computador, mas o texto vai pro Groq, nos Estados Unidos. Pra assunto sigiloso tem outro atalho, que não manda nada.
- São 100 limpezas por dia em cada modelo, no plano grátis (26/12/2026). O Groq pode pedir cartão, mas o plano Free não cobra.
- A chave do Groq você cola direto no Handy. Nunca no chat do agente.
- Dá pra voltar atrás: a skill explica como desfazer.

## Novidades

Quando sai skill nova, eu aviso por e-mail. O cadastro tá em [joaobarbosa.ia.br/links](https://www.joaobarbosa.ia.br/links).

Feito por João Filho, [@joaofilhoia](https://www.threads.com/@joaofilhoia). Licença MIT. O Handy é um projeto livre de CJ Pais. Este repositório não tem ligação com o Handy nem com o Groq.
