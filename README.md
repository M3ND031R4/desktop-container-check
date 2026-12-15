# Ciclo de um contêiner no Docker Desktop para Linux

Este projeto aberto e não comercial testa um programa C que escreve a soma de 3 e 5 e aguarda um sinal simples em arquivo. O ensaio acompanha a mesma instância na janela de contêineres do Docker Desktop e compara o resultado com o texto registrado pela aplicação.

## O que o verificador exige

- Um contexto `desktop-linux` isolado, servido pelo Docker Desktop.
- Imagem construída a partir do programa local compilado estaticamente. O contêiner usa rede desativada e não recebe volumes do hospedeiro.
- Mesmo nome, ID completo e identificador da imagem nas três observações. O nome e o estado precisam aparecer na mesma linha da janela. O programa usa a interface de linha de comando para criar, iniciar e concluir a tarefa.
- Saída de processo zero. O conteúdo de `/result.txt` deve coincidir, byte a byte, com o texto de saída e com `sum=8` seguido de uma quebra LF.

A linha `DESKTOP_ROW` registra a soma da tela, os dados da inspeção e pequenos recortes de texto reconhecido por OCR. O identificador curto entra nos recortes quando também for reconhecido. A captura completa fica apenas na memória da máquina. A linha `DESKTOP_RESULT` é emitida após as conferências. Um registro parcial não basta para aprovar o ensaio.

## Uso

Para testar somente as comparações, use `python3 -I -B check.py --test`. Este modo independe de um ambiente gráfico.

A integração destina-se exclusivamente ao executor descartável e público indicado no fluxo manual do projeto. Prepara uma sessão MATE em monitor virtual, um usuário de teste sem senha de login no grupo KVM e as dependências da distribuição. O pacote do [Docker Desktop para Ubuntu](https://docs.docker.com/desktop/setup/install/linux/ubuntu/) é obtido diretamente do fabricante e conferido pelo SHA-256 publicado nas [notas de versão](https://docs.docker.com/desktop/release-notes/). A Docker [não oferece suporte ao uso do Desktop Linux em virtualização aninhada](https://docs.docker.com/desktop/setup/install/linux/). A experiência verifica o funcionamento observado nessa configuração.

Acione o fluxo somente após verificar a elegibilidade do uso e aceitar o [contrato da Docker](https://www.docker.com/legal/docker-subscription-service-agreement/). A confirmação fica desmarcada por padrão. Quando o operador a confirma explicitamente, o programa procura o botão de aceite no diálogo reconhecido. Nenhum cadastro ou assinatura é criado. O fluxo pode falhar se a janela, o idioma, a disponibilidade de KVM ou os pacotes mudarem. Não há acionamento em push, agendamento, envio de artefatos ou cache.

A licença MIT cobre somente o código deste projeto. O Docker Desktop e os demais componentes continuam sujeitos às licenças de seus respectivos titulares.


A checagem confirma a API KVM e os diretórios privados do mesmo usuário antes de iniciar o aplicativo. Uma negativa de acesso interrompe o ensaio. O diagnóstico separa os componentes e lista somente categorias previamente definidas, sem copiar logs da sessão.

A interação com o diálogo exige que a janela ativa pertença ao programa instalado. A confirmação requer o botão no rodapé, em posição estável, com os termos visíveis e consentimento do operador. O teste verifica a transição para outra tela e observações do contexto `desktop-linux`. Uma falha nessa etapa não provoca um novo clique de aceite.
