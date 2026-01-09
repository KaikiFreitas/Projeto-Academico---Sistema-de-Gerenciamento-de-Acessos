# Sistema de Controle de Acesso

Projeto desenvolvido para fins acadêmicos e de estudo, com foco em **Programação Orientada a Objetos**, **segurança de autenticação** e **persistência de dados**.

O sistema implementa um controle de acesso com usuários comuns e administradores, incluindo login seguro, gerenciamento de sessões e registro de histórico de acessos.

---

## 📌 Objetivo do Projeto

Este projeto foi criado com o objetivo de:

* Praticar conceitos de **Programação Orientada a Objetos (POO)**
* Implementar um sistema realista de **login e autenticação**
* Trabalhar com **hash de senhas e segurança básica**
* Integrar **interface gráfica**, **lógica de negócio** e **banco de dados**
* Servir como projeto de **portfólio acadêmico**

---

## 🛠️ Tecnologias Utilizadas

* **Python**
* **SQLite** (banco de dados local)
* **bcrypt** (hash e verificação de senhas)
* **secrets** (geração de credenciais seguras)
* **Tkinter** (interface gráfica)
* **Git / GitHub**

---

## ⚙️ Funcionalidades

* Cadastro de usuários
* Login com autenticação segura (hash + salt)
* Diferenciação de permissões:

  * Usuário comum
  * Administrador
* Geração automática de credenciais seguras
* Registro de entrada e saída de usuários
* Controle de sessões ativas
* Histórico de acessos
* Logout seguro

---

## 🔐 Segurança

* Senhas **não são armazenadas em texto puro**
* Utilização de **bcrypt** para hash e verificação de senhas
* Uso de **salt** para aumentar a segurança
* Banco de dados local (SQLite), voltado para fins educacionais

> ⚠️ Este projeto não tem como objetivo ser utilizado em produção, mas sim para aprendizado e demonstração de conceitos.

---

## ▶️ Como Executar o Projeto

1. Clone o repositório:

```bash
git clone  https://github.com/KaikiFreitas/Projeto-Academico---Sistema-de-Gerenciamento-de-Acessos.git
```

2. Acesse a pasta do projeto:

```bash
cd Projeto-Academico---Sistema-de-Gerenciamento-de-Acessos
```

3. Instale as dependências necessárias:

```bash
pip install bcrypt
```

4. Execute o arquivo principal:

```bash
python main.py
```

---

## 📚 Aprendizados

Durante o desenvolvimento deste projeto, foram praticados conceitos como:

* Estruturação de código orientado a objetos
* Separação de responsabilidades
* Autenticação e segurança básica
* Manipulação de banco de dados SQLite
* Controle de sessões e histórico
* Boas práticas iniciais de versionamento com Git

---

## 🚀 Possíveis Melhorias Futuras

* Separação do código em módulos
* Implementação de variáveis de ambiente
* Interface gráfica mais moderna
* Migração do projeto para **C# / .NET**
* Uso de um banco de dados mais robusto (ex: PostgreSQL ou SQL Server)

---

## 👨‍💻 Autor

Desenvolvido por **Kaiki Freitas**
Estudante de Ciência da Computação

---

## 📄 Observação

Este projeto foi desenvolvido com fins **educacionais e de portfólio**, não contendo dados reais de usuários.
