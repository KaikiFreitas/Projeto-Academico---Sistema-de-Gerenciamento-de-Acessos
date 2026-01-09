import customtkinter as ctk
import bcrypt
import sqlite3
from tkinter import messagebox
from datetime import datetime

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

ADMIN_CREDENTIAL = "99999999999"


def conectar():
    return sqlite3.connect('aps.db')


def listar_cargos():
    return ["Administrador", "Pesquisador Sênior", "Técnico de Laboratório", "Financeiro", "Recursos Humanos"]


def criar_tabelas():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("PRAGMA foreign_keys = ON;")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios
        (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            credencial INT NOT NULL UNIQUE,
            nome TEXT NOT NULL,
            senha TEXT NOT NULL,
            cargo TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS registros
        (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            acesso TEXT,
            entrada DATETIME,
            saida DATETIME,
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
        )
    """)

    conexao.commit()
    conexao.close()


criar_tabelas()


def criar_admin():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT 1 FROM usuarios WHERE credencial = ?", (ADMIN_CREDENTIAL,))

    if cursor.fetchone() is None:
        senha_padrao = "admin"
        senha_criptograda = bcrypt.hashpw(senha_padrao.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

        cursor.execute("INSERT INTO usuarios (credencial, nome, senha, cargo) VALUES (?, ?, ?, ?)",
                       (ADMIN_CREDENTIAL, "admin", senha_criptograda, "Administrador"))
        conexao.commit()

    conexao.close()


criar_admin()


def registrar_entrada(usuario_id, acesso="Login"):
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("INSERT INTO registros (usuario_id, acesso, entrada) VALUES (?, ?, ?)",
                   (usuario_id, acesso, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

    conexao.commit()
    conexao.close()


def registrar_saida(usuario_id):
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT id FROM registros WHERE usuario_id = ? AND saida IS NULL ORDER BY entrada DESC LIMIT 1",
                   (usuario_id,))

    resultado = cursor.fetchone()

    if resultado:
        cursor.execute("UPDATE registros SET saida = ? WHERE id = ?",
                       (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), resultado[0]))
        conexao.commit()

    conexao.close()


def listar_historicos():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("""
        SELECT r.id, u.nome, r.acesso, r.entrada, r.saida
        FROM registros r
        JOIN usuarios u ON r.usuario_id = u.id
        ORDER BY r.entrada DESC
    """)

    resultado = cursor.fetchall()
    conexao.close()

    return resultado


def listar_usuarios_ativos_por_sala(acesso):
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("""
        SELECT u.nome, u.cargo
        FROM registros r
        JOIN usuarios u ON r.usuario_id = u.id
        WHERE r.saida IS NULL AND r.acesso = ?
        ORDER BY u.nome
    """, (acesso,))

    resultado = cursor.fetchall()
    conexao.close()
    return resultado


def credencial_aleatoria(cursor):
    import secrets

    while True:
        credencial = secrets.randbelow(10 ** 11)
        cursor.execute("SELECT 1 FROM usuarios WHERE credencial = ?", (credencial,))
        if cursor.fetchone() is None:
            return credencial


def cadastrar_usuario(nome, senha, cargo):
    if not nome or not senha or not cargo:
        messagebox.showerror("Erro", "Preencha todos os campos.")
        return None

    conexao = conectar()
    cursor = conexao.cursor()

    nova_credencial = credencial_aleatoria(cursor)
    senha_hash = bcrypt.hashpw(senha.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    cursor.execute("INSERT INTO usuarios (credencial, nome, senha, cargo) VALUES (?, ?, ?, ?)",
                   (nova_credencial, nome, senha_hash, cargo))
    conexao.commit()
    conexao.close()

    return nova_credencial


def listar_usuarios():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT id, credencial, nome, cargo FROM usuarios ORDER BY nome")

    resultado = cursor.fetchall()

    conexao.close()

    return resultado


def buscar_usuario_por_id(id_usuario):
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT id, credencial, nome, senha, cargo FROM usuarios WHERE id = ?", (id_usuario,))
    resultado = cursor.fetchone()
    conexao.close()
    return resultado


def atualizar_usuario(id_usuario, novo_nome, nova_senha, novo_cargo, senha_antiga_hash):
    conexao = conectar()
    cursor = conexao.cursor()

    if nova_senha:
        senha_hash = bcrypt.hashpw(nova_senha.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    else:
        senha_hash = senha_antiga_hash

    cursor.execute("UPDATE usuarios SET nome = ?, senha = ?, cargo = ? WHERE id = ?",
                   (novo_nome, senha_hash, novo_cargo, id_usuario))
    conexao.commit()

    success = cursor.rowcount > 0
    if success:
        messagebox.showinfo('Sucesso', 'Usuario atualizado!')
    else:
        messagebox.showerror('Erro', 'Usuario nao encontrado ou dados iguais.')

    conexao.close()

    return success


def deletar_usuario(id_ou_credencial):
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("DELETE FROM usuarios WHERE id = ? OR credencial = ?",
                   (id_ou_credencial, id_ou_credencial))
    conexao.commit()

    success = cursor.rowcount > 0
    if success:
        messagebox.showinfo('Sucesso', 'Usuario deletado!')
    else:
        messagebox.showerror('Erro', 'Usuario nao encontrado!')

    conexao.close()

    return success


def verificar_login(credencial, senha):
    if not credencial or not senha:
        messagebox.showerror("Erro", "Preencha todos os campos.")
        return False, None, False, None, None

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM usuarios WHERE credencial = ?", (credencial,))
    resultado = cursor.fetchone()

    if resultado is None:
        messagebox.showerror("Erro", "Credencial nao encontrada.")
        conexao.close()
        return False, None, False, None, None

    senha_correta = bcrypt.checkpw(senha.encode('utf-8'), resultado[3].encode('utf-8'))

    if senha_correta:
        is_admin = (credencial == ADMIN_CREDENTIAL)
        registrar_entrada(resultado[0], "Login")
        conexao.close()
        return True, resultado[2], is_admin, resultado[0], resultado[4]
    else:
        messagebox.showerror("Erro", "Senha incorreta.")
        conexao.close()
        return False, None, False, None, None


class SistemaUsuarios(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("BIONEXT")
        self.center_window(1000, 600)

        self.usuario_logado = None
        self.usuario_id = None
        self.is_admin = False
        self.usuario_cargo = None
        self.historico = ["login"]

        self.criar_telas()
        self.mostrar_tela("login")

    def center_window(self, width, height):
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')

    def mostrar_tela(self, nome_tela):
        if self.historico[-1] != nome_tela:
            self.historico.append(nome_tela)

        if nome_tela == "listar":
            self.atualizar_lista_usuarios()
        elif nome_tela == "editar":
            self.atualizar_lista_editar()
        elif nome_tela == "deletar":
            self.atualizar_lista_deletar()
        elif nome_tela == "historico":
            self.atualizar_historico()

        for frame in self.frames.values():
            frame.pack_forget()
        self.frames[nome_tela].pack(fill="both", expand=True)

    def criar_cabecalho(self, frame_pai):
        title_frame = ctk.CTkFrame(frame_pai, corner_radius=12, fg_color="white")
        title_frame.pack(fill="x", pady=12, padx=12)

        ctk.CTkLabel(title_frame, text="BIONEXT", font=("Arial", 20, "bold"), text_color="#2C5CCE").pack(side="left",
                                                                                                         anchor='w',
                                                                                                         padx=(24, 18),
                                                                                                         pady=12)

        return title_frame

    def voltar_tela_anterior(self):
        if len(self.historico) > 1:
            self.historico.pop()
            self.mostrar_tela(self.historico[-1])

    def fazer_login(self):
        credencial = self.entrada_credencial.get()
        senha = self.entrada_senha.get()

        sucesso, nome_usuario, is_admin, usuario_id, cargo = verificar_login(credencial, senha)
        if sucesso:
            self.usuario_logado = nome_usuario
            self.usuario_id = usuario_id
            self.is_admin = is_admin
            self.usuario_cargo = cargo

            if is_admin:
                self.mostrar_tela("menu_admin")
            else:
                self.mostrar_tela("menu_usuario")

    def criar_telas(self):
        self.frames = {
            "login": self.tela_login(),
        }

        self.frames.update({
            "menu_admin": self.tela_menu_admin(),
            "menu_usuario": self.tela_menu_usuario(),
            "cadastro": self.tela_cadastro(),
            "listar": self.tela_listar(),
            "editar": self.tela_editar(),
            "deletar": self.tela_deletar(),
            "navegacao": self.tela_navegacao(),
            "historico": self.tela_historico(),
            "predio_a": self.tela_predio_a(),
            "predio_b": self.tela_predio_b(),
            "bloco_pesquisa": self.tela_bloco_pesquisa(),
            "bloco_administrativo": self.tela_bloco_administrativo(),
            "bloco_producao": self.tela_bloco_producao(),
            "sala_pcr": self.tela_sala_pcr(),
            "sala_sequenciamento": self.tela_sala_sequenciamento(),
            "sala_cultura": self.tela_sala_cultura(),
            "sala_microscopia": self.tela_sala_microscopia(),
            "sala_bioinformatica": self.tela_sala_bioinformatica(),
            "sala_reitoria": self.tela_sala_reitoria(),
            "sala_diretoria": self.tela_sala_diretoria(),
            "sala_financeiro": self.tela_sala_financeiro(),
            "sala_rh": self.tela_sala_rh(),
            "sala_reunioes": self.tela_sala_reunioes(),
            "sala_insumos": self.tela_sala_insumos(),
            "sala_qualidade": self.tela_sala_qualidade(),
            "sala_embalagem": self.tela_sala_embalagem(),
            "sala_estoque": self.tela_sala_estoque(),
            "sala_expedicao": self.tela_sala_expedicao()
        })

    def tela_login(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        white_frame = ctk.CTkFrame(frame, fg_color="white", corner_radius=12)
        white_frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(white_frame, text="BIONEXT", font=("Arial", 32, "bold"), text_color="#2C5CCE").pack(pady=60)

        ctk.CTkLabel(white_frame, text="Credencial", font=("Arial", 16)).pack(anchor='w', padx=24)
        self.entrada_credencial = ctk.CTkEntry(white_frame, font=("Arial", 16), width=380, height=50,
                                               border_color="#DDE6F9", corner_radius=4, fg_color="#DDE6F9")
        self.entrada_credencial.pack(pady=12, padx=24)

        ctk.CTkLabel(white_frame, text="Senha", font=("Arial", 16)).pack(anchor='w', padx=24)
        self.entrada_senha = ctk.CTkEntry(white_frame, font=("Arial", 16), show="•", width=380, height=50,
                                          border_color="#DDE6F9", corner_radius=4, fg_color="#DDE6F9")
        self.entrada_senha.pack(pady=(12, 0), padx=24)

        ctk.CTkButton(white_frame, text="Entrar", font=("Arial", 16, "bold"), width=200, height=50, fg_color="#2C5CCE",
                      hover_color="#2B52AF", corner_radius=4, command=self.fazer_login).pack(pady=60)

        return frame

    def tela_menu_admin(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, fg_color="#DDE6F9")
        middle_frame.pack(fill="both", expand=True)

        admin_frame = ctk.CTkFrame(middle_frame, corner_radius=12, fg_color="white")
        admin_frame.pack(side="left", fill="both", expand=True, pady=(0, 12), padx=(12, 6))

        user_frame = ctk.CTkFrame(middle_frame, corner_radius=12, fg_color="white")
        user_frame.pack(side="right", fill="both", expand=True, pady=(0, 12), padx=(6, 12))

        admin_title_frame = ctk.CTkFrame(admin_frame, corner_radius=4, fg_color="#DDE6F9")
        admin_title_frame.pack(fill="x", pady=24, padx=24)

        ctk.CTkLabel(admin_title_frame, text="PAINEL DO ADMINISTRADOR", font=("Arial", 18, "bold"),
                     text_color="#2C5CCE").pack(pady=12)

        botoes_admin = [
            ("Registrar Novo Usuário", "cadastro"),
            ("Atualizar Dados de Usuário", "editar"),
            ("Remover Usuário", "deletar"),
            ("Lista de Colaboradores", "listar"),
        ]
        for texto, destino in botoes_admin:
            cmd = lambda d=destino: self.mostrar_tela(d)
            ctk.CTkButton(admin_frame, text="  " + texto, font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                          hover_color="#2B52AF", corner_radius=4, command=cmd).pack(side="top", fill="x", pady=(0, 12),
                                                                                    padx=24)

        botao_historio = [
            ("Histórico de Acessos", "historico")
        ]

        for texto, destino in botao_historio:
            cmd = lambda d=destino: self.mostrar_tela(d)
            ctk.CTkButton(admin_frame, text="  " + texto, font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                          hover_color="#2B52AF", corner_radius=4, command=cmd).pack(side="bottom", fill="x",
                                                                                    pady=(6, 24), padx=24)

        user_title_frame = ctk.CTkFrame(user_frame, corner_radius=4, fg_color="#DDE6F9")
        user_title_frame.pack(fill="x", pady=24, padx=24)

        ctk.CTkLabel(user_title_frame, text="PAINEL DO USUÁRIO", font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        botoes_user = [
            ("Prédio A (Pesquisa)", "predio_a"),
            ("Prédio B (Produção)", "predio_b")
        ]

        for texto, destino in botoes_user:
            cmd = lambda d=destino: self.mostrar_tela(d)
            ctk.CTkButton(user_frame, text="  " + texto, font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                          hover_color="#2B52AF", corner_radius=4, command=cmd).pack(side="top", fill="x", pady=(0, 12),
                                                                                    padx=24)

        botao_logout = [
            ("Encerrar Sessão", "login")
        ]

        for texto, destino in botao_logout:
            cmd = lambda: self.logout()
            ctk.CTkButton(user_frame, text="  " + texto, font=("Arial", 16, "bold"), height=50, fg_color="#C5271C",
                          hover_color="#AE231A", corner_radius=4, command=cmd).pack(side="bottom", fill="x",
                                                                                    pady=(6, 24), padx=24)

        return frame

    def tela_menu_usuario(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, fg_color="#DDE6F9")
        middle_frame.pack(fill="both", expand=True)

        user_panel = ctk.CTkFrame(middle_frame, corner_radius=12, fg_color="white")
        user_panel.pack(fill="both", pady=(0, 12), padx=12, expand=True)

        user_title_frame = ctk.CTkFrame(user_panel, corner_radius=4, fg_color="#DDE6F9")
        user_title_frame.pack(fill="x", pady=24, padx=24)

        ctk.CTkLabel(user_title_frame, text="PAINEL DO USUÁRIO", font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        botoes_user = [
            ("Prédio A (Pesquisa)", "predio_a"),
            ("Prédio B (Produção)", "predio_b")
        ]

        for texto, destino in botoes_user:
            cmd = lambda d=destino: self.mostrar_tela(d)
            ctk.CTkButton(user_panel, text="  " + texto, font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                          hover_color="#2B52AF", corner_radius=4, command=cmd).pack(side="top", fill="x", pady=(0, 12),
                                                                                    padx=24)

        botao_logout = [
            ("Encerrar Sessão", "login")
        ]

        for texto, destino in botao_logout:
            cmd = lambda: self.logout()
            ctk.CTkButton(user_panel, text="  " + texto, font=("Arial", 16, "bold"), height=50, fg_color="#C5271C",
                          hover_color="#AE231A", corner_radius=4, command=cmd).pack(side="bottom", fill="x",
                                                                                    pady=(24, 24), padx=24)

        return frame

    def logout(self):
        if self.usuario_id:
            registrar_saida(self.usuario_id)
        self.usuario_logado = None
        self.usuario_id = None
        self.is_admin = False
        self.usuario_cargo = None
        if hasattr(self, 'entrada_credencial') and self.entrada_credencial.winfo_exists():
            self.entrada_credencial.delete(0, "end")
        if hasattr(self, 'entrada_senha') and self.entrada_senha.winfo_exists():
            self.entrada_senha.delete(0, "end")
        self.historico = ["login"]
        self.mostrar_tela("login")

    def tela_cadastro(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, fg_color="#DDE6F9")
        middle_frame.pack(fill="both", expand=True)

        register_frame = ctk.CTkFrame(middle_frame, corner_radius=12, fg_color="white")
        register_frame.pack(side="left", fill="both", expand=True, pady=(0, 12), padx=(12, 6))

        data_frame = ctk.CTkFrame(middle_frame, corner_radius=12, fg_color="white")
        data_frame.pack(side="right", fill="both", expand=True, pady=(0, 12), padx=(6, 12))

        register_title_frame = ctk.CTkFrame(register_frame, corner_radius=4, fg_color="#DDE6F9")
        register_title_frame.pack(fill="x", pady=(24, 12), padx=24)
        ctk.CTkLabel(register_title_frame, text="REGISTRAR NOVO USUARIO", font=("Arial", 18, "bold"),
                     text_color="#2C5CCE").pack(pady=12)

        ctk.CTkLabel(register_frame, text="Nome", font=("Arial", 16), anchor="w").pack(fill="x", padx=24)
        self.entrada_nome_cadastro = ctk.CTkEntry(register_frame, font=("Arial", 16), corner_radius=4, height=35,
                                                  fg_color="#DDE6F9", border_color="#DDE6F9")
        self.entrada_nome_cadastro.pack(fill="x", padx=24, pady=6)

        ctk.CTkLabel(register_frame, text="Senha", font=("Arial", 16), anchor="w").pack(fill="x", padx=24)
        self.entrada_senha_cadastro = ctk.CTkEntry(register_frame, font=("Arial", 16), show="•", corner_radius=4,
                                                   height=35, fg_color="#DDE6F9", border_color="#DDE6F9")
        self.entrada_senha_cadastro.pack(fill="x", padx=24, pady=6)

        ctk.CTkLabel(register_frame, text="Cargo", font=("Arial", 16), anchor="w").pack(fill="x", padx=24)
        self.menu_cargo_cadastro = ctk.CTkOptionMenu(register_frame, values=listar_cargos(), font=("Arial", 16),
                                                     text_color="black", corner_radius=4, height=35, fg_color="#DDE6F9",
                                                     button_color="#DDE6F9", button_hover_color="#DDE6F9")
        self.menu_cargo_cadastro.set(listar_cargos()[0])
        self.menu_cargo_cadastro.pack(fill="x", padx=24, pady=6)

        ctk.CTkButton(register_frame, text="Cadastrar Novo Usuário", font=("Arial", 16, "bold"), height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", corner_radius=4, command=self.executar_cadastro).pack(
            side="bottom", padx=24, pady=24, fill="x")

        data_title_frame = ctk.CTkFrame(data_frame, corner_radius=4, fg_color="#DDE6F9")
        data_title_frame.pack(fill="x", pady=(24, 12), padx=24)
        ctk.CTkLabel(data_title_frame, text="DADOS IMPORTANTES", font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        ctk.CTkLabel(data_frame, text="ID", font=("Arial", 16), text_color="#D7DAE0", anchor="w").pack(fill="x",
                                                                                                       padx=24)
        self.label_id_cadastrado = ctk.CTkLabel(data_frame, text="", font=("Arial", 16), anchor="w", corner_radius=4,
                                                height=35, fg_color="#D7DAE0")
        self.label_id_cadastrado.pack(fill="x", padx=24, pady=6)

        ctk.CTkLabel(data_frame, text="Credencial", font=("Arial", 16), text_color="#D7DAE0", anchor="w").pack(fill="x",
                                                                                                               padx=24)
        self.label_credencial_cadastrado = ctk.CTkLabel(data_frame, text="", font=("Arial", 16), anchor="w",
                                                        corner_radius=4, height=35, fg_color="#D7DAE0")
        self.label_credencial_cadastrado.pack(fill="x", padx=24, pady=6)

        button_frame = ctk.CTkFrame(data_frame, fg_color="white")
        button_frame.pack(fill="x", padx=24, pady=24, side="bottom")

        ctk.CTkButton(button_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="right")
        ctk.CTkButton(button_frame, text="Copiar a Credencial", font=("Arial", 16, "bold"), corner_radius=4, width=296,
                      height=50, fg_color="#2C5CCE", hover_color="#2B52AF", command=self.copiar_credencial).pack(
            side="right", padx=12)

        return frame

    def copiar_credencial(self):
        credencial = self.label_credencial_cadastrado.cget("text")
        if credencial:
            self.clipboard_clear()
            self.clipboard_append(credencial)
            messagebox.showinfo("Sucesso", "Credencial copiada para a área de transferência!")

    def executar_cadastro(self):
        nome = self.entrada_nome_cadastro.get()
        senha = self.entrada_senha_cadastro.get()
        cargo = self.menu_cargo_cadastro.get()

        if not nome or not senha or not cargo:
            messagebox.showerror("Erro", "Preencha todos os campos.")
            return

        credencial = cadastrar_usuario(nome, senha, cargo)
        if credencial:
            conexao = conectar()
            cursor = conexao.cursor()
            cursor.execute("SELECT id FROM usuarios WHERE credencial = ?", (credencial,))
            id_usuario = cursor.fetchone()[0]
            conexao.close()

            self.label_id_cadastrado.configure(text=str(id_usuario))
            self.label_credencial_cadastrado.configure(text=str(credencial))
            messagebox.showinfo("Sucesso", f"Usuário cadastrado! ID: {id_usuario} | Credencial: {credencial}")
            self.entrada_nome_cadastro.delete(0, "end")
            self.entrada_senha_cadastro.delete(0, "end")
            self.menu_cargo_cadastro.set(listar_cargos()[0])

    def tela_listar(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, corner_radius=12, fg_color="white")
        middle_frame.pack(fill="both", pady=(0, 12), padx=12, expand=True)

        list_frame = ctk.CTkFrame(middle_frame, corner_radius=4, fg_color="#DDE6F9")
        list_frame.pack(fill="both", pady=(24, 0), padx=24, expand=True)

        ctk.CTkLabel(list_frame, text="LISTA DE COLABORADORES", font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        self.texto_lista = ctk.CTkTextbox(list_frame, font=("Arial", 16), fg_color="#C0D1F3", corner_radius=4,
                                          state="disabled")
        self.texto_lista.pack(pady=(0, 12), padx=12, fill="both", expand=True)

        button_frame = ctk.CTkFrame(middle_frame, fg_color="white")
        button_frame.pack(fill="x", padx=24, pady=24)

        ctk.CTkButton(button_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="right")
        ctk.CTkButton(button_frame, text="Atualizar Lista dos Colaboradores", font=("Arial", 16, "bold"),
                      corner_radius=4, width=296, height=50, fg_color="#2C5CCE", hover_color="#2B52AF",
                      command=self.atualizar_lista_usuarios).pack(side="right", padx=12)

        return frame

    def atualizar_lista_usuarios(self):
        usuarios = listar_usuarios()
        self.texto_lista.configure(state="normal")
        self.texto_lista.delete("1.0", "end")

        if usuarios:
            for usuario in usuarios:
                self.texto_lista.insert("end",
                                        f"ID: {usuario[0]} | Credencial: {usuario[1]} | Nome: {usuario[2]} | Cargo: {usuario[3]}\n")
        else:
            self.texto_lista.insert("end", "Nenhum usuario cadastrado.")
        self.texto_lista.configure(state="disabled")

    def tela_editar(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, fg_color="#DDE6F9")
        middle_frame.pack(fill="both", expand=True)

        edit_frame = ctk.CTkFrame(middle_frame, corner_radius=12, fg_color="white")
        edit_frame.pack(side="left", fill="both", expand=True, pady=(0, 12), padx=(12, 6))

        list_frame = ctk.CTkFrame(middle_frame, corner_radius=12, fg_color="white")
        list_frame.pack(side="right", fill="both", expand=True, pady=(0, 12), padx=(6, 12))

        edit_title_frame = ctk.CTkFrame(edit_frame, corner_radius=4, fg_color="#DDE6F9")
        edit_title_frame.pack(fill="x", pady=(24, 12), padx=24)
        ctk.CTkLabel(edit_title_frame, text="EDITAR USUÁRIO", font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        ctk.CTkLabel(edit_frame, text="ID do Usuário", font=("Arial", 16), anchor="w").pack(fill="x", padx=24)
        self.entrada_id_editar = ctk.CTkEntry(edit_frame, font=("Arial", 16), corner_radius=4, height=35,
                                              fg_color="#DDE6F9", border_color="#DDE6F9")
        self.entrada_id_editar.pack(fill="x", padx=24, pady=6)

        ctk.CTkLabel(edit_frame, text="Novo Nome (Opcional)", font=("Arial", 16), anchor="w").pack(fill="x", padx=24)
        self.entrada_novo_nome = ctk.CTkEntry(edit_frame, font=("Arial", 16), corner_radius=4, height=35,
                                              fg_color="#DDE6F9", border_color="#DDE6F9")
        self.entrada_novo_nome.pack(fill="x", padx=24, pady=6)

        ctk.CTkLabel(edit_frame, text="Nova Senha (Opcional)", font=("Arial", 16), anchor="w").pack(fill="x", padx=24)
        self.entrada_nova_senha = ctk.CTkEntry(edit_frame, font=("Arial", 16), show="•", corner_radius=4, height=35,
                                               fg_color="#DDE6F9", border_color="#DDE6F9")
        self.entrada_nova_senha.pack(fill="x", padx=24, pady=6)

        ctk.CTkLabel(edit_frame, text="Novo Cargo (Opcional)", font=("Arial", 16), anchor="w").pack(fill="x", padx=24)
        self.menu_novo_cargo = ctk.CTkOptionMenu(edit_frame, values=listar_cargos(), font=("Arial", 16),
                                                 text_color="black", corner_radius=4, height=35, fg_color="#DDE6F9",
                                                 button_color="#DDE6F9", button_hover_color="#DDE6F9")
        self.menu_novo_cargo.set(listar_cargos()[0])
        self.menu_novo_cargo.pack(fill="x", padx=24, pady=6)

        ctk.CTkButton(edit_frame, text="Salvar Alterações", font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                      hover_color="#2B52AF", corner_radius=4, command=self.executar_edicao).pack(side="bottom", padx=24,
                                                                                                 pady=24, fill="x")

        list2_frame = ctk.CTkFrame(list_frame, corner_radius=4, fg_color="#DDE6F9")
        list2_frame.pack(fill="both", pady=(24, 0), padx=24, expand=True)

        ctk.CTkLabel(list2_frame, text="LISTA DE COLABORADORES", font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        self.lista_usuarios_editar = ctk.CTkTextbox(list2_frame, font=("Arial", 16), fg_color="#C0D1F3",
                                                    corner_radius=4, state="disabled")
        self.lista_usuarios_editar.pack(pady=(0, 12), padx=12, fill="both", expand=True)

        button_frame = ctk.CTkFrame(list_frame, fg_color="white")
        button_frame.pack(fill="x", padx=24, pady=24)

        ctk.CTkButton(button_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="right")
        ctk.CTkButton(button_frame, text="Atualizar Lista dos Colaboradores", font=("Arial", 16, "bold"),
                      corner_radius=4, width=296, height=50, fg_color="#2C5CCE", hover_color="#2B52AF",
                      command=self.atualizar_lista_editar).pack(side="right", padx=12)

        return frame

    def atualizar_lista_editar(self):
        usuarios = listar_usuarios()
        self.lista_usuarios_editar.configure(state="normal")
        self.lista_usuarios_editar.delete("1.0", "end")

        if usuarios:
            for usuario in usuarios:
                self.lista_usuarios_editar.insert("end",
                                                  f"ID: {usuario[0]} | Credencial: {usuario[1]} | Nome: {usuario[2]} | Cargo: {usuario[3]}\n")
        else:
            self.lista_usuarios_editar.insert("end", "Nenhum usuario cadastrado.")
        self.lista_usuarios_editar.configure(state="disabled")

    def executar_edicao(self):
        id_usuario_str = self.entrada_id_editar.get()
        novo_nome = self.entrada_novo_nome.get()
        nova_senha = self.entrada_nova_senha.get()
        novo_cargo_selecionado = self.menu_novo_cargo.get()

        if not id_usuario_str:
            messagebox.showerror("Erro", "O ID do usuário é obrigatório.")
            return

        try:
            id_usuario = int(id_usuario_str)
        except ValueError:
            messagebox.showerror("Erro", "ID do usuário inválido.")
            return

        usuario_existente = buscar_usuario_por_id(id_usuario)

        if not usuario_existente:
            messagebox.showerror("Erro", "Usuário não encontrado.")
            return

        nome_atual = usuario_existente[2]
        senha_hash_atual = usuario_existente[3]
        cargo_atual = usuario_existente[4]

        nome_final = novo_nome if novo_nome else nome_atual

        senha_hash_final = senha_hash_atual

        cargo_final = novo_cargo_selecionado if novo_cargo_selecionado and novo_cargo_selecionado != listar_cargos()[
            0] else cargo_atual

        if atualizar_usuario(id_usuario, nome_final, nova_senha, cargo_final, senha_hash_final):
            self.entrada_id_editar.delete(0, "end")
            self.entrada_novo_nome.delete(0, "end")
            self.entrada_nova_senha.delete(0, "end")
            self.menu_novo_cargo.set(listar_cargos()[0])
            self.atualizar_lista_editar()

    def tela_deletar(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, fg_color="#DDE6F9")
        middle_frame.pack(fill="both", expand=True)

        delete_frame = ctk.CTkFrame(middle_frame, corner_radius=12, fg_color="white")
        delete_frame.pack(side="left", fill="both", expand=True, pady=(0, 12), padx=(12, 6))

        list_frame = ctk.CTkFrame(middle_frame, corner_radius=12, fg_color="white")
        list_frame.pack(side="right", fill="both", expand=True, pady=(0, 12), padx=(6, 12))

        delete_title_frame = ctk.CTkFrame(delete_frame, corner_radius=4, fg_color="#DDE6F9")
        delete_title_frame.pack(fill="x", pady=(24, 12), padx=24, side="top")

        ctk.CTkLabel(delete_title_frame, text="REMOVER USUÁRIO", font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        ctk.CTkLabel(delete_frame, text="ID / Credencial do Usuário", font=("Arial", 16), anchor="w").pack(fill="x",
                                                                                                           padx=24)
        self.entrada_deletar = ctk.CTkEntry(delete_frame, font=("Arial", 16), corner_radius=4, height=35,
                                            fg_color="#DDE6F9", border_color="#DDE6F9")
        self.entrada_deletar.pack(fill="x", padx=24, pady=6)

        ctk.CTkButton(delete_frame, text="Remover Usuário", font=("Arial", 16, "bold"), fg_color="#C5271C",
                      corner_radius=4, hover_color="#AE231A", height=50, command=self.executar_delecao).pack(
            side="bottom", padx=24, pady=24, fill="x")

        list2_frame = ctk.CTkFrame(list_frame, corner_radius=4, fg_color="#DDE6F9")
        list2_frame.pack(fill="both", pady=(24, 0), padx=24, expand=True)

        ctk.CTkLabel(list2_frame, text="LISTA DE COLABORADORES", font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        self.lista_usuarios_deletar = ctk.CTkTextbox(list2_frame, font=("Arial", 16), fg_color="#C0D1F3",
                                                     corner_radius=4, state="disabled")
        self.lista_usuarios_deletar.pack(pady=(0, 12), padx=12, fill="both", expand=True)

        button_frame = ctk.CTkFrame(list_frame, fg_color="white")
        button_frame.pack(fill="x", padx=24, pady=24)

        ctk.CTkButton(button_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="right")
        ctk.CTkButton(button_frame, text="Atualizar Lista dos Colaboradores", font=("Arial", 16, "bold"),
                      corner_radius=4, width=296, height=50, fg_color="#2C5CCE", hover_color="#2B52AF",
                      command=self.atualizar_lista_deletar).pack(side="right", padx=12)

        return frame

    def atualizar_lista_deletar(self):
        usuarios = listar_usuarios()
        self.lista_usuarios_deletar.configure(state="normal")
        self.lista_usuarios_deletar.delete("1.0", "end")

        if usuarios:
            for usuario in usuarios:
                self.lista_usuarios_deletar.insert("end",
                                                   f"ID: {usuario[0]} | Credencial: {usuario[1]} | Nome: {usuario[2]} | Cargo: {usuario[3]}\n")
        else:
            self.lista_usuarios_deletar.insert("end", "Nenhum usuario cadastrado.")
        self.lista_usuarios_deletar.configure(state="disabled")

    def executar_delecao(self):
        id_ou_cred = self.entrada_deletar.get()
        if not id_ou_cred:
            messagebox.showerror("Erro", "Digite um ID ou credencial.")
            return

        if deletar_usuario(id_ou_cred):
            self.entrada_deletar.delete(0, "end")
            self.atualizar_lista_deletar()

    def tela_historico(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, corner_radius=12, fg_color="white")
        middle_frame.pack(fill="both", pady=(0, 12), padx=12, expand=True)

        log_frame = ctk.CTkFrame(middle_frame, corner_radius=4, fg_color="#DDE6F9")
        log_frame.pack(fill="both", pady=(24, 0), padx=24, expand=True)

        ctk.CTkLabel(log_frame, text="HISTÓRICO DE ACESSOS", font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        self.texto_historico = ctk.CTkTextbox(log_frame, font=("Arial", 16), fg_color="#C0D1F3", corner_radius=4,
                                              state="disabled")
        self.texto_historico.pack(pady=(0, 12), padx=12, fill="both", expand=True)

        button_frame = ctk.CTkFrame(middle_frame, fg_color="white")
        button_frame.pack(fill="x", padx=24, pady=24)

        ctk.CTkButton(button_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="right")
        ctk.CTkButton(button_frame, text="Atualizar Histórico", font=("Arial", 16, "bold"), corner_radius=4, width=296,
                      height=50, fg_color="#2C5CCE", hover_color="#2B52AF", command=self.atualizar_historico).pack(
            side="right", padx=12)

        return frame

    def atualizar_historico(self):
        historicos = listar_historicos()
        self.texto_historico.configure(state="normal")
        self.texto_historico.delete("1.0", "end")

        if historicos:
            for historico in historicos:
                saida = historico[4] if historico[4] else "Ativo"
                self.texto_historico.insert("end",
                                            f"Usuario: {historico[1]} | Acesso: {historico[2]} | Entrada: {historico[3]} | Saida: {saida}\n")
        else:
            self.texto_historico.insert("end", "Nenhum registro de acesso encontrado.")
        self.texto_historico.configure(state="disabled")

    def tela_navegacao(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, corner_radius=12, fg_color="white")
        middle_frame.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.8, relheight=0.7)

        nav_title_frame = ctk.CTkFrame(middle_frame, corner_radius=4, fg_color="#DDE6F9")
        nav_title_frame.pack(fill="x", pady=24, padx=24)
        ctk.CTkLabel(nav_title_frame, text="SELECIONE O PRÉDIO", font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        ctk.CTkButton(middle_frame, text="Prédio A (Pesquisa)", font=("Arial", 16, "bold"), height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", corner_radius=4,
                      command=lambda: self.mostrar_tela("predio_a")).pack(fill="x", pady=12, padx=24)
        ctk.CTkButton(middle_frame, text="Prédio B (Produção)", font=("Arial", 16, "bold"), height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", corner_radius=4,
                      command=lambda: self.mostrar_tela("predio_b")).pack(fill="x", pady=12, padx=24)

        ctk.CTkButton(middle_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="bottom",
                                                                                                         pady=24,
                                                                                                         padx=24,
                                                                                                         anchor="e")

        return frame

    def tela_predio_a(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, corner_radius=12, fg_color="white")
        middle_frame.pack(fill="both", pady=(0, 12), padx=12, expand=True)

        nav_title_frame = ctk.CTkFrame(middle_frame, corner_radius=4, fg_color="#DDE6F9")
        nav_title_frame.pack(fill="x", pady=24, padx=24)
        ctk.CTkLabel(nav_title_frame, text="SELECIONE O BLOCO (PRÉDIO A)", font=("Arial", 18, "bold"),
                     text_color="#2C5CCE").pack(pady=12)

        buttons_frame = ctk.CTkFrame(middle_frame, fg_color="white")
        buttons_frame.pack(fill="x", padx=24)

        ctk.CTkButton(buttons_frame, text="Pesquisa", font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                      hover_color="#2B52AF", corner_radius=4,
                      command=lambda: self.mostrar_tela("bloco_pesquisa")).grid(row=0, column=0, padx=(0, 6),
                                                                                sticky="ew")
        ctk.CTkButton(buttons_frame, text="Administrativo", font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                      hover_color="#2B52AF", corner_radius=4,
                      command=lambda: self.mostrar_tela("bloco_administrativo")).grid(row=0, column=1, padx=(6, 0),
                                                                                      sticky="ew")

        buttons_frame.grid_columnconfigure(0, weight=1)
        buttons_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(middle_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="bottom",
                                                                                                         pady=24,
                                                                                                         padx=24,
                                                                                                         anchor="e")

        return frame

    def tela_predio_b(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, corner_radius=12, fg_color="white")
        middle_frame.pack(fill="both", pady=(0, 12), padx=12, expand=True)

        nav_title_frame = ctk.CTkFrame(middle_frame, corner_radius=4, fg_color="#DDE6F9")
        nav_title_frame.pack(fill="x", pady=24, padx=24)
        ctk.CTkLabel(nav_title_frame, text="SELECIONE O BLOCO (PRÉDIO B)", font=("Arial", 18, "bold"),
                     text_color="#2C5CCE").pack(pady=12)

        ctk.CTkButton(middle_frame, text="Produção", font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                      hover_color="#2B52AF", corner_radius=4,
                      command=lambda: self.mostrar_tela("bloco_producao")).pack(fill="x", padx=24)

        ctk.CTkButton(middle_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="bottom",
                                                                                                         pady=24,
                                                                                                         padx=24,
                                                                                                         anchor="e")

        return frame

    def tela_bloco_pesquisa(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, corner_radius=12, fg_color="white")
        middle_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        nav_title_frame = ctk.CTkFrame(middle_frame, corner_radius=4, fg_color="#DDE6F9")
        nav_title_frame.pack(fill="x", pady=24, padx=24)
        ctk.CTkLabel(nav_title_frame, text="SELECIONE O LABORATÓRIO (PESQUISA)", font=("Arial", 18, "bold"),
                     text_color="#2C5CCE").pack(pady=12)

        buttons_frame = ctk.CTkFrame(middle_frame, fg_color="white")
        buttons_frame.pack(fill="x", padx=18)

        salas_pesquisa = [
            ("Laboratório de PCR", "sala_pcr"),
            ("Laboratório de Sequenciamento", "sala_sequenciamento"),
            ("Laboratório de Cultura Celular", "sala_cultura"),
            ("Sala de Microscopia", "sala_microscopia"),
            ("Laboratório de Bioinformática", "sala_bioinformatica")
        ]

        for i, (texto, destino) in enumerate(salas_pesquisa):
            row = i // 2
            col = i % 2
            ctk.CTkButton(buttons_frame, text=texto, font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                          hover_color="#2B52AF", corner_radius=4,
                          command=lambda d=destino: self.mostrar_tela(d)).grid(row=row, column=col, padx=6, pady=6,
                                                                               sticky="ew")

        buttons_frame.grid_columnconfigure(0, weight=1)
        buttons_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(middle_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="bottom",
                                                                                                         pady=24,
                                                                                                         padx=24,
                                                                                                         anchor="e")

        return frame

    def tela_bloco_administrativo(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, corner_radius=12, fg_color="white")
        middle_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        nav_title_frame = ctk.CTkFrame(middle_frame, corner_radius=4, fg_color="#DDE6F9")
        nav_title_frame.pack(fill="x", pady=24, padx=24)
        ctk.CTkLabel(nav_title_frame, text="SELECIONE O SETOR (ADMINISTRATIVO)", font=("Arial", 18, "bold"),
                     text_color="#2C5CCE").pack(pady=12)

        buttons_frame = ctk.CTkFrame(middle_frame, fg_color="white")
        buttons_frame.pack(fill="x", padx=18)

        salas_adm = [
            ("Reitoria", "sala_reitoria"),
            ("Diretoria de Pesquisa", "sala_diretoria"),
            ("Financeiro", "sala_financeiro"),
            ("Recursos Humanos", "sala_rh"),
            ("Sala de Reuniões", "sala_reunioes")
        ]

        for i, (texto, destino) in enumerate(salas_adm):
            row = i // 2
            col = i % 2
            ctk.CTkButton(buttons_frame, text=texto, font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                          hover_color="#2B52AF", corner_radius=4,
                          command=lambda d=destino: self.mostrar_tela(d)).grid(row=row, column=col, padx=6, pady=6,
                                                                               sticky="ew")

        buttons_frame.grid_columnconfigure(0, weight=1)
        buttons_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(middle_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="bottom",
                                                                                                         pady=24,
                                                                                                         padx=24,
                                                                                                         anchor="e")

        return frame

    def tela_bloco_producao(self):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, corner_radius=12, fg_color="white")
        middle_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        nav_title_frame = ctk.CTkFrame(middle_frame, corner_radius=4, fg_color="#DDE6F9")
        nav_title_frame.pack(fill="x", pady=24, padx=24)
        ctk.CTkLabel(nav_title_frame, text="SELECIONE O SETOR (PRODUÇÃO)", font=("Arial", 18, "bold"),
                     text_color="#2C5CCE").pack(pady=12)

        buttons_frame = ctk.CTkFrame(middle_frame, fg_color="white")
        buttons_frame.pack(fill="x", padx=18)

        salas_producao = [
            ("Produção de Insumos", "sala_insumos"),
            ("Controle de Qualidade", "sala_qualidade"),
            ("Embalagem", "sala_embalagem"),
            ("Estoque", "sala_estoque"),
            ("Expedição", "sala_expedicao")
        ]

        for i, (texto, destino) in enumerate(salas_producao):
            row = i // 2
            col = i % 2
            ctk.CTkButton(buttons_frame, text=texto, font=("Arial", 16, "bold"), height=50, fg_color="#2C5CCE",
                          hover_color="#2B52AF", corner_radius=4,
                          command=lambda d=destino: self.mostrar_tela(d)).grid(row=row, column=col, padx=6, pady=6,
                                                                               sticky="ew")

        buttons_frame.grid_columnconfigure(0, weight=1)
        buttons_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(middle_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="bottom",
                                                                                                         pady=24,
                                                                                                         padx=24,
                                                                                                         anchor="e")

        return frame

    def criar_tela_sala(self, nome_sala, descritivo, acesso_id):
        frame = ctk.CTkFrame(self, fg_color="#DDE6F9")
        frame.pack(fill="both", expand=True)

        self.criar_cabecalho(frame)

        middle_frame = ctk.CTkFrame(frame, corner_radius=12, fg_color="white")
        middle_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        title_frame = ctk.CTkFrame(middle_frame, corner_radius=4, fg_color="#DDE6F9")
        title_frame.pack(fill="x", pady=24, padx=24)
        ctk.CTkLabel(title_frame, text=nome_sala.upper(), font=("Arial", 18, "bold"), text_color="#2C5CCE").pack(
            pady=12)

        ctk.CTkLabel(middle_frame, text=descritivo, font=("Arial", 16), wraplength=700).pack(padx=24)

        ctk.CTkButton(middle_frame, text="Voltar", font=("Arial", 16, "bold"), corner_radius=4, width=126, height=50,
                      fg_color="#2C5CCE", hover_color="#2B52AF", command=self.voltar_tela_anterior).pack(side="bottom",
                                                                                                         pady=24,
                                                                                                         padx=24,
                                                                                                         anchor="e")

        return frame

    def tela_sala_pcr(self):
        return self.criar_tela_sala("Laboratório de PCR - Sala 101",
                                    "Espaço dedicado à Reação em Cadeia da Polimerase, essencial para amplificação de DNA.",
                                    "Laboratorio de PCR")

    def tela_sala_sequenciamento(self):
        return self.criar_tela_sala("Laboratório de Sequenciamento - Sala 102",
                                    "Contém equipamentos de sequenciamento genômico de alta precisão.",
                                    "Laboratorio de Sequenciamento")

    def tela_sala_cultura(self):
        return self.criar_tela_sala("Laboratório de Cultura Celular - Sala 103",
                                    "Ambiente estéril para o crescimento e manipulação de culturas celulares e de microrganismos.",
                                    "Laboratorio de Cultura Celular")

    def tela_sala_microscopia(self):
        return self.criar_tela_sala("Sala de Microscopia - Sala 104",
                                    "Equipada com microscópios avançados para visualização e análise de amostras biológicas.",
                                    "Sala de Microscopia")

    def tela_sala_bioinformatica(self):
        return self.criar_tela_sala("Laboratório de Bioinformática - Sala 105",
                                    "Área de trabalho computacional para análise e processamento de dados genômicos e proteômicos.",
                                    "Laboratorio de Bioinformatica")

    def tela_sala_reitoria(self):
        return self.criar_tela_sala("Reitoria - Sala 201", "Gabinete da Reitoria, centro da administração superior.",
                                    "Reitoria")

    def tela_sala_diretoria(self):
        return self.criar_tela_sala("Diretoria de Pesquisa - Sala 202",
                                    "Setor responsável pela coordenação e gestão dos projetos de pesquisa científica.",
                                    "Diretoria de Pesquisa")

    def tela_sala_financeiro(self):
        return self.criar_tela_sala("Financeiro - Sala 203",
                                    "Departamento que gerencia orçamentos, contas a pagar e receber e a saúde financeira da empresa.",
                                    "Financeiro")

    def tela_sala_rh(self):
        return self.criar_tela_sala("Recursos Humanos - Sala 204",
                                    "Setor que cuida de contratações, benefícios, treinamento e desenvolvimento de pessoal.",
                                    "RH")

    def tela_sala_reunioes(self):
        return self.criar_tela_sala("Sala de Reuniões - Sala 205",
                                    "Espaço multiuso para encontros de equipes, apresentações e videoconferências.",
                                    "Sala de Reunioes")

    def tela_sala_insumos(self):
        return self.criar_tela_sala("Produção de Insumos - Sala 401",
                                    "Área onde são fabricados e preparados os reagentes e materiais essenciais para os kits e produtos.",
                                    "Producao de Insumos")

    def tela_sala_qualidade(self):
        return self.criar_tela_sala("Controle de Qualidade - Sala 402",
                                    "Setor de verificação e testes rigorosos para garantir a conformidade dos produtos com os padrões exigidos.",
                                    "Controle de Qualidade")

    def tela_sala_embalagem(self):
        return self.criar_tela_sala("Embalagem - Sala 403",
                                    "Local onde os produtos finais são acondicionados e rotulados para distribuição.",
                                    "Embalagem")

    def tela_sala_estoque(self):
        return self.criar_tela_sala("Estoque - Sala 404",
                                    "Armazenamento controlado de matéria-prima, insumos e produtos acabados.",
                                    "Estoque")

    def tela_sala_expedicao(self):
        return self.criar_tela_sala("Expedição - Sala 405",
                                    "Ponto de envio e logística de saída dos produtos para clientes e distribuidores.",
                                    "Expedicao")


if __name__ == "__main__":
    try:
        app = SistemaUsuarios()
        app.mainloop()
    except Exception as e:
        print(f"Erro ao executar o sistema: {e}")
        messagebox.showerror("Erro", f"Falha ao iniciar o sistema: {e}")