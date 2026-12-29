export type PublicPageKey = "termos" | "privacidade" | "suporte";

const UPDATED_AT = "29 de dezembro de 2026";

interface Section {
  heading: string;
  paragraphs: string[];
}

const PAGES: Record<PublicPageKey, { title: string; intro: string; sections: Section[] }> = {
  termos: {
    title: "Termos de uso",
    intro:
      "Estes termos regulam o uso do LeiaNota, sistema de leitura e conferência de documentos e contas a pagar. Ao criar uma conta ou usar o serviço, você concorda com eles.",
    sections: [
      {
        heading: "1. O serviço",
        paragraphs: [
          "O LeiaNota recebe documentos enviados pela sua organização (notas, boletos, recibos e arquivos de texto), extrai campos como fornecedor, valor e vencimento e apresenta o resultado para conferência humana antes de qualquer uso financeiro.",
          "A extração é automática e pode errar, principalmente em layouts novos. Nenhum valor extraído deve ser pago sem a conferência de uma pessoa da sua organização. O LeiaNota não executa pagamentos nem movimenta dinheiro.",
        ],
      },
      {
        heading: "2. Conta e organização",
        paragraphs: [
          "Cada conta pertence a uma organização e os dados são isolados por organização. Você é responsável pelas credenciais da sua conta, pelos usuários que convidar e pelos documentos que enviar.",
          "Envie apenas documentos que a sua organização tem direito de tratar. Não envie conteúdo ilícito nem dados de terceiros sem base legal.",
        ],
      },
      {
        heading: "3. Fase de piloto",
        paragraphs: [
          "O serviço está em fase de piloto controlado. Recursos, limites e disponibilidade podem mudar com aviso prévio razoável, e interrupções podem ocorrer para manutenção.",
          "Enquanto durar o piloto, mantenha cópia própria dos documentos importantes. A exportação dos dados da organização está disponível dentro do sistema.",
        ],
      },
      {
        heading: "4. Responsabilidades",
        paragraphs: [
          "Trabalhamos para manter o serviço disponível e os dados protegidos, mas não garantimos operação ininterrupta nem precisão total da extração. Decisões financeiras tomadas a partir dos dados conferidos são da sua organização.",
          "Nada nestes termos limita direitos que a lei brasileira garante ao consumidor ou ao titular de dados pessoais.",
        ],
      },
      {
        heading: "5. Encerramento e alterações",
        paragraphs: [
          "Você pode pedir o encerramento da conta e a exclusão dos dados pelos canais de suporte. Podemos suspender contas que violem estes termos, com aviso quando possível.",
          "Alterações relevantes nestes termos serão comunicadas dentro do sistema ou pelo e-mail cadastrado antes de valerem.",
        ],
      },
    ],
  },
  privacidade: {
    title: "Política de privacidade",
    intro:
      "Esta política explica, conforme a Lei Geral de Proteção de Dados (LGPD), quais dados o LeiaNota trata, para quê e quais são os seus direitos.",
    sections: [
      {
        heading: "1. Dados tratados",
        paragraphs: [
          "Dados de conta: nome, e-mail, senha (guardada apenas como hash) e organização. Dados de uso: documentos enviados, campos extraídos, registros de auditoria das ações na organização e registros técnicos de acesso e erro.",
          "Os documentos que você envia podem conter dados pessoais de terceiros (por exemplo, CPF em uma nota). Nesses casos, a sua organização é a controladora e o LeiaNota atua como operador, tratando os dados apenas para prestar o serviço contratado.",
        ],
      },
      {
        heading: "2. Finalidades e bases legais",
        paragraphs: [
          "Usamos os dados para operar o serviço (execução de contrato), proteger contas e prevenir abuso (legítimo interesse e segurança), cumprir obrigações legais e responder a solicitações de suporte.",
          "Não vendemos dados pessoais e não usamos os documentos da sua organização para publicidade.",
        ],
      },
      {
        heading: "3. Compartilhamento e infraestrutura",
        paragraphs: [
          "O serviço roda em provedores de infraestrutura que tratam dados sob nossas instruções: hospedagem da aplicação, banco de dados e armazenamento de arquivos, e provedor de inteligência artificial para busca e respostas sobre os documentos, quando esse recurso é usado.",
          "Cada organização acessa somente os próprios dados. O acesso interno é restrito ao necessário para operação e suporte.",
        ],
      },
      {
        heading: "4. Retenção e exclusão",
        paragraphs: [
          "Os dados ficam enquanto a conta estiver ativa. Ao encerrar a conta, os dados da organização são excluídos ou anonimizados, salvo retenção exigida por lei ou necessária para defesa de direitos.",
          "Você pode exportar os dados da organização dentro do sistema antes de encerrar a conta.",
        ],
      },
      {
        heading: "5. Seus direitos (LGPD)",
        paragraphs: [
          "Você pode pedir confirmação de tratamento, acesso, correção, portabilidade, anonimização ou exclusão dos seus dados pessoais, além de informações sobre compartilhamento, pelos canais indicados na página de suporte.",
          "Se o pedido envolver documentos enviados pela sua organização, podemos direcionar a solicitação ao administrador dela, que é o controlador desses dados.",
        ],
      },
      {
        heading: "6. Segurança",
        paragraphs: [
          "Aplicamos isolamento por organização, senhas com hash, sessão em cookie protegido, limites de requisições, validação de arquivos enviados e registros de auditoria. Nenhum sistema é totalmente imune a incidentes; se um incidente relevante ocorrer, comunicaremos os afetados e a ANPD conforme a lei.",
        ],
      },
    ],
  },
  suporte: {
    title: "Suporte",
    intro:
      "Durante o piloto controlado, o suporte é feito pelo mesmo canal em que a sua conta foi criada ou contratada. Use esse canal também para pedidos de privacidade e encerramento de conta.",
    sections: [
      {
        heading: "Como pedir ajuda",
        paragraphs: [
          "Descreva o problema, a tela em que ele ocorreu e o horário aproximado. Não envie senhas, chaves de acesso nem documentos reais por canais inseguros; para reproduzir um erro de extração, um documento fictício com o mesmo layout costuma bastar.",
          "Respondemos em dias úteis, na ordem de chegada. Incidentes que impeçam o acesso de todas as organizações têm prioridade.",
        ],
      },
      {
        heading: "Antes de chamar",
        paragraphs: [
          "Confira se o documento tem texto extraível: foto ou digitalização sem OCR ainda não é lida nesta fase. Verifique também se o campo errado pode ser corrigido na própria tela de conferência, que registra a correção na auditoria.",
          "Para levar os dados com você, use a exportação da organização e a exportação CSV de contas a pagar, disponíveis dentro do sistema.",
        ],
      },
      {
        heading: "Privacidade e conta",
        paragraphs: [
          "Pedidos de acesso, correção ou exclusão de dados pessoais e de encerramento de conta são recebidos pelo mesmo canal de suporte e respondidos dentro dos prazos da LGPD.",
        ],
      },
    ],
  },
};

export function publicPageFromPath(pathname: string): PublicPageKey | null {
  const normalized = pathname.replace(/\/+$/, "");
  if (normalized === "/termos") return "termos";
  if (normalized === "/privacidade") return "privacidade";
  if (normalized === "/suporte") return "suporte";
  return null;
}

export function PublicPage({ page }: { page: PublicPageKey }) {
  const content = PAGES[page];
  return (
    <main className="mx-auto min-h-screen w-full max-w-3xl px-4 py-10 text-ink">
      <a
        href="/"
        className="inline-flex min-h-11 items-center text-xl font-bold tracking-tight text-ink"
      >
        LeiaNota
      </a>
      <h1 className="mt-4 text-3xl font-bold tracking-tight text-ink">{content.title}</h1>
      <p className="mt-2 text-sm text-muted">
        Última atualização: {UPDATED_AT}
      </p>
      <p className="mt-6 max-w-2xl leading-7 text-secondary">{content.intro}</p>
      {content.sections.map((section) => (
        <section key={section.heading} className="mt-8">
          <h2 className="text-lg font-bold text-ink">{section.heading}</h2>
          {section.paragraphs.map((paragraph) => (
            <p key={paragraph} className="mt-3 max-w-2xl leading-7 text-secondary">
              {paragraph}
            </p>
          ))}
        </section>
      ))}
      <footer className="mt-12 flex flex-wrap gap-x-5 gap-y-2 border-t border-line pt-6 text-sm font-semibold text-navy">
        <a href="/termos" className="min-h-11 py-2">Termos de uso</a>
        <a href="/privacidade" className="min-h-11 py-2">Privacidade</a>
        <a href="/suporte" className="min-h-11 py-2">Suporte</a>
        <a href="/" className="min-h-11 py-2">Entrar</a>
      </footer>
    </main>
  );
}
