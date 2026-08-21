import os
import datetime
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from git import Repo, GitCommandError, Git

# Configuração inicial de tema
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class GitVisualApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Git Visual Helper - Full Manager")
        self.geometry("1100x750")

        self.repo = None
        self.repo_path = ""

        # Layout Principal em Abas (Tabview)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        # Abas da Aplicação
        self.tab_workspace = self.tabview.add("Workspace & Commit")
        self.tab_history = self.tabview.add("Histórico & Rollback")
        self.tab_clone = self.tabview.add("Git Clone")
        self.tab_config = self.tabview.add("Configurações & GitHub Token")

        # Construir conteúdo das abas
        self._build_workspace_tab()
        self._build_history_tab()
        self._build_clone_tab()
        self._build_config_tab()

    # ==========================================
    # ABA 1: WORKSPACE & COMMIT
    # ==========================================
    def _build_workspace_tab(self):
        self.tab_workspace.grid_columnconfigure(1, weight=1)
        self.tab_workspace.grid_rowconfigure(0, weight=1)

        # Barra Lateral
        sidebar = ctk.CTkFrame(self.tab_workspace, width=320)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        btn_open = ctk.CTkButton(sidebar, text="Abrir Repositório Local", command=self.open_repository)
        btn_open.pack(fill="x", padx=10, pady=10)

        self.lbl_path = ctk.CTkLabel(sidebar, text="Nenhum repositório aberto", wraplength=280, justify="left")
        self.lbl_path.pack(fill="x", padx=10, pady=(0, 10))

        lbl_files = ctk.CTkLabel(sidebar, text="Arquivos Modificados / Untracked:", font=("Arial", 13, "bold"))
        lbl_files.pack(anchor="w", padx=10, pady=(10, 5))

        self.txt_files = ctk.CTkTextbox(sidebar, width=280)
        self.txt_files.pack(fill="both", expand=True, padx=10, pady=5)

        btn_refresh = ctk.CTkButton(sidebar, text="Atualizar Status", fg_color="gray", command=self.refresh_status)
        btn_refresh.pack(fill="x", padx=10, pady=10)

        # Painel Principal
        main_panel = ctk.CTkFrame(self.tab_workspace)
        main_panel.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        main_panel.grid_columnconfigure(0, weight=1)
        main_panel.grid_rowconfigure(3, weight=1)

        lbl_commit = ctk.CTkLabel(main_panel, text="Mensagem do Commit:", font=("Arial", 14, "bold"))
        lbl_commit.grid(row=0, column=0, sticky="w", padx=10, pady=(10, 5))

        self.txt_commit_msg = ctk.CTkTextbox(main_panel, height=90)
        self.txt_commit_msg.grid(row=1, column=0, sticky="ew", padx=10, pady=5)

        lbl_logs = ctk.CTkLabel(main_panel, text="Logs do Sistema / Git Output:", font=("Arial", 12))
        lbl_logs.grid(row=2, column=0, sticky="w", padx=10, pady=(10, 0))

        self.txt_logs = ctk.CTkTextbox(main_panel)
        self.txt_logs.grid(row=3, column=0, sticky="nsew", padx=10, pady=5)

        # Botões de Ação
        actions_frame = ctk.CTkFrame(main_panel, fg_color="transparent")
        actions_frame.grid(row=4, column=0, sticky="ew", padx=10, pady=10)

        btn_commit = ctk.CTkButton(
            actions_frame, text="Commit (Stage All)", fg_color="#28a745", hover_color="#218838", command=self.make_commit
        )
        btn_commit.pack(side="left", padx=5)

        btn_push = ctk.CTkButton(
            actions_frame, text="Push (GitHub)", fg_color="#007bff", hover_color="#0069d9", command=self.push_changes
        )
        btn_push.pack(side="left", padx=5)

    # ==========================================
    # ABA 2: HISTÓRICO & ROLLBACK (NOVA)
    # ==========================================
    def _build_history_tab(self):
        self.tab_history.grid_columnconfigure(0, weight=1)
        self.tab_history.grid_rowconfigure(2, weight=1)

        # Painel de Botões de Ação Superior
        action_bar = ctk.CTkFrame(self.tab_history)
        action_bar.grid(row=0, column=0, sticky="ew", padx=10, pady=10)

        btn_rollback_head = ctk.CTkButton(
            action_bar,
            text="⚠️ Rollback p/ Último Commit (git reset --hard)",
            fg_color="#dc3545",
            hover_color="#bd2130",
            command=self.rollback_to_head,
        )
        btn_rollback_head.pack(side="left", padx=10, pady=10)

        btn_refresh_hist = ctk.CTkButton(
            action_bar, text="Atualizar Histórico", fg_color="gray", command=self.load_commit_history
        )
        btn_refresh_hist.pack(side="left", padx=10, pady=10)

        # Título da Lista
        lbl_hist_title = ctk.CTkLabel(self.tab_history, text="Histórico de Commits Recentes:", font=("Arial", 14, "bold"))
        lbl_hist_title.grid(row=1, column=0, sticky="w", padx=10, pady=(5, 0))

        # Lista de Commits
        self.txt_history = ctk.CTkTextbox(self.tab_history, font=("Consolas", 12))
        self.txt_history.grid(row=2, column=0, sticky="nsew", padx=10, pady=5)

        # Rodapé de Ação em Commit Selecionado
        selected_frame = ctk.CTkFrame(self.tab_history)
        selected_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=10)

        lbl_select = ctk.CTkLabel(selected_frame, text="Hash do Commit Selecionado:")
        lbl_select.pack(side="left", padx=10)

        self.entry_selected_hash = ctk.CTkEntry(selected_frame, placeholder_text="Copie/cole o hash aqui...", width=250)
        self.entry_selected_hash.pack(side="left", padx=5)

        btn_reset_hash = ctk.CTkButton(
            selected_frame,
            text="Restaurar neste Commit",
            fg_color="#fd7e14",
            hover_color="#e06b0d",
            command=self.rollback_to_specific_commit,
        )
        btn_reset_hash.pack(side="left", padx=10)

    # ==========================================
    # ABA 3: GIT CLONE
    # ==========================================
    def _build_clone_tab(self):
        container = ctk.CTkFrame(self.tab_clone)
        container.pack(fill="both", expand=True, padx=20, pady=20)

        lbl_title = ctk.CTkLabel(container, text="Clonar Repositório Remoto", font=("Arial", 16, "bold"))
        lbl_title.pack(anchor="w", padx=10, pady=10)

        lbl_url = ctk.CTkLabel(container, text="URL do Repositório (ex: https://github.com/usuario/repo.git):")
        lbl_url.pack(anchor="w", padx=10, pady=(10, 2))

        self.entry_clone_url = ctk.CTkEntry(container, placeholder_text="https://github.com/...", width=600)
        self.entry_clone_url.pack(anchor="w", padx=10, pady=5)

        lbl_dest = ctk.CTkLabel(container, text="Pasta de Destino:")
        lbl_dest.pack(anchor="w", padx=10, pady=(10, 2))

        dest_frame = ctk.CTkFrame(container, fg_color="transparent")
        dest_frame.pack(anchor="w", padx=10, pady=5)

        self.entry_clone_dest = ctk.CTkEntry(dest_frame, placeholder_text="Caminho da pasta...", width=480)
        self.entry_clone_dest.pack(side="left", padx=(0, 10))

        btn_browse = ctk.CTkButton(dest_frame, text="Buscar...", width=100, command=self.browse_clone_destination)
        btn_browse.pack(side="left")

        btn_clone = ctk.CTkButton(
            container, text="Clonar Repositório", fg_color="#17a2b8", hover_color="#138496", command=self.execute_clone
        )
        btn_clone.pack(anchor="w", padx=10, pady=20)

    # ==========================================
    # ABA 4: CONFIGURAÇÕES, TEMAS E TOKEN
    # ==========================================
    def _build_config_tab(self):
        container = ctk.CTkFrame(self.tab_config)
        container.pack(fill="both", expand=True, padx=20, pady=20)

        # SEÇÃO 1: Aparência / Tema
        lbl_theme_title = ctk.CTkLabel(container, text="Aparência da Aplicação", font=("Arial", 16, "bold"))
        lbl_theme_title.pack(anchor="w", padx=10, pady=(10, 5))

        lbl_theme = ctk.CTkLabel(container, text="Modo de Exibição:")
        lbl_theme.pack(anchor="w", padx=10, pady=2)

        self.option_theme = ctk.CTkOptionMenu(
            container, values=["Dark", "Light", "System"], command=self.change_theme_mode
        )
        self.option_theme.set("Dark")
        self.option_theme.pack(anchor="w", padx=10, pady=5)

        ctk.CTkFrame(container, height=2, fg_color="gray30").pack(fill="x", padx=10, pady=15)

        # SEÇÃO 2: Usuário e E-mail Git
        lbl_git_user = ctk.CTkLabel(container, text="Configuração de Identidade Git (git config)", font=("Arial", 16, "bold"))
        lbl_git_user.pack(anchor="w", padx=10, pady=(5, 5))

        lbl_username = ctk.CTkLabel(container, text="Nome de Usuário (user.name):")
        lbl_username.pack(anchor="w", padx=10, pady=2)
        self.entry_username = ctk.CTkEntry(container, placeholder_text="Seu Nome", width=400)
        self.entry_username.pack(anchor="w", padx=10, pady=2)

        lbl_email = ctk.CTkLabel(container, text="E-mail (user.email):")
        lbl_email.pack(anchor="w", padx=10, pady=2)
        self.entry_email = ctk.CTkEntry(container, placeholder_text="seu.email@exemplo.com", width=400)
        self.entry_email.pack(anchor="w", padx=10, pady=2)

        btn_save_identity = ctk.CTkButton(container, text="Salvar Identidade Git", command=self.save_git_identity)
        btn_save_identity.pack(anchor="w", padx=10, pady=10)

        ctk.CTkFrame(container, height=2, fg_color="gray30").pack(fill="x", padx=10, pady=15)

        # SEÇÃO 3: Autenticação GitHub (PAT)
        lbl_auth = ctk.CTkLabel(container, text="Autenticação GitHub (Personal Access Token)", font=("Arial", 16, "bold"))
        lbl_auth.pack(anchor="w", padx=10, pady=(5, 5))

        lbl_pat_info = ctk.CTkLabel(
            container,
            text="Insira o seu Personal Access Token (PAT) do GitHub para autenticar operações de Push/Pull sem senha:",
            wraplength=600,
            justify="left",
        )
        lbl_pat_info.pack(anchor="w", padx=10, pady=2)

        self.entry_token = ctk.CTkEntry(container, placeholder_text="ghp_xxxxxxxxxxxxxxxxxxxx", show="*", width=500)
        self.entry_token.pack(anchor="w", padx=10, pady=5)

        btn_apply_token = ctk.CTkButton(
            container, text="Aplicar Token no Repositório Atual", fg_color="#6f42c1", hover_color="#59339d", command=self.apply_github_token
        )
        btn_apply_token.pack(anchor="w", padx=10, pady=10)

    # ==========================================
    # LÓGICA E MÉTODOS
    # ==========================================
    def log(self, text):
        """Escreve mensagem no console de logs."""
        self.txt_logs.insert("end", f"{text}\n")
        self.txt_logs.see("end")

    def change_theme_mode(self, new_mode: str):
        ctk.set_appearance_mode(new_mode)
        self.log(f"Tema alterado para: {new_mode}")

    def open_repository(self):
        selected_directory = filedialog.askdirectory(title="Selecione a pasta do repositório Git")
        if selected_directory:
            try:
                self.repo = Repo(selected_directory)
                if self.repo.bare:
                    messagebox.showerror("Erro", "Repositório inválido.")
                    return

                self.repo_path = selected_directory
                self.lbl_path.configure(text=f"Pasta: {os.path.basename(selected_directory)}")
                self.log(f"Repositório carregado: {selected_directory}")

                # Carregar nome e e-mail
                config_reader = self.repo.config_reader()
                try:
                    name = config_reader.get_value("user", "name")
                    self.entry_username.delete(0, "end")
                    self.entry_username.insert(0, name)
                except Exception:
                    pass

                try:
                    email = config_reader.get_value("user", "email")
                    self.entry_email.delete(0, "end")
                    self.entry_email.insert(0, email)
                except Exception:
                    pass

                self.refresh_status()
                self.load_commit_history()

            except Exception as e:
                messagebox.showerror("Erro", f"Não foi possível abrir como repositório Git:\n{str(e)}")

    def refresh_status(self):
        if not self.repo:
            return

        self.txt_files.delete("1.0", "end")

        changed_files = [item.a_path for item in self.repo.index.diff(None)]
        untracked_files = self.repo.untracked_files
        all_changes = changed_files + untracked_files

        if not all_changes:
            self.txt_files.insert("end", "Nenhuma alteração detectada.")
        else:
            for f in all_changes:
                self.txt_files.insert("end", f"• {f}\n")

        self.log("Status atualizado.")

    def load_commit_history(self):
        """Carrega os últimos 30 commits do repositório ativo na aba de histórico."""
        if not self.repo:
            return

        self.txt_history.delete("1.0", "end")
        try:
            commits = list(self.repo.iter_commits(max_count=30))
            if not commits:
                self.txt_history.insert("end", "Nenhum commit encontrado no histórico.")
                return

            for c in commits:
                dt = datetime.datetime.fromtimestamp(c.committed_date).strftime("%Y-%m-%d %H:%M:%S")
                short_hash = c.hexsha[:7]
                first_line_msg = c.message.strip().split("\n")[0]

                line = f"[{short_hash}] {dt} - {first_line_msg} ({c.author.name})\n"
                self.txt_history.insert("end", line)

            self.log("Histórico de commits atualizado.")
        except Exception as e:
            self.txt_history.insert("end", f"Erro ao carregar histórico: {str(e)}")

    def rollback_to_head(self):
        """Descarta todas as alterações não salvas no repositório (git reset --hard HEAD)."""
        if not self.repo:
            messagebox.showwarning("Aviso", "Abra um repositório primeiro.")
            return

        confirm = messagebox.askyesno(
            "Confirmar Rollback",
            "ATENÇÃO: Isso irá descartar TODAS as alterações não salvas no seu projeto e voltar para o estado do último commit.\n\nDeseja continuar?",
            icon="warning",
        )

        if confirm:
            try:
                self.repo.git.reset("--hard", "HEAD")
                self.repo.git.clean("-fd")  # Remove arquivos e diretórios untracked
                self.log("Rollback concluído! Projeto restaurado para o estado do último commit (HEAD).")
                messagebox.showinfo("Sucesso", "Todas as alterações não salvas foram descartadas!")
                self.refresh_status()
            except Exception as e:
                messagebox.showerror("Erro no Rollback", f"Erro ao restaurar: {str(e)}")
                self.log(f"Erro no rollback: {str(e)}")

    def rollback_to_specific_commit(self):
        """Restaura o repositório para o hash informado."""
        if not self.repo:
            messagebox.showwarning("Aviso", "Abra um repositório primeiro.")
            return

        target_hash = self.entry_selected_hash.get().strip()
        if not target_hash:
            messagebox.showwarning("Aviso", "Insira o hash do commit (ex: 7a3b9c1).")
            return

        confirm = messagebox.askyesno(
            "Confirmar Reset",
            f"Deseja redefinir o repositório para o commit [{target_hash}]?\n\nIsso descartará alterações não salvas.",
            icon="warning",
        )

        if confirm:
            try:
                self.repo.git.reset("--hard", target_hash)
                self.log(f"Repositório redefinido para o commit {target_hash}.")
                messagebox.showinfo("Sucesso", f"Projeto restaurado para o commit {target_hash}!")
                self.refresh_status()
                self.load_commit_history()
            except Exception as e:
                messagebox.showerror("Erro no Reset", f"Não foi possível voltar ao commit informado:\n{str(e)}")

    def make_commit(self):
        if not self.repo:
            messagebox.showwarning("Aviso", "Abra um repositório primeiro.")
            return

        commit_msg = self.txt_commit_msg.get("1.0", "end-1c").strip()
        if not commit_msg:
            messagebox.showwarning("Aviso", "Digite uma mensagem de commit.")
            return

        try:
            self.repo.git.add(A=True)
            self.log("Todos os arquivos foram adicionados ao Stage (git add .)")

            new_commit = self.repo.index.commit(commit_msg)
            self.log(f"Commit realizado com sucesso! Hash: {new_commit.hexsha[:7]}")

            self.txt_commit_msg.delete("1.0", "end")
            self.refresh_status()
            self.load_commit_history()
        except Exception as e:
            self.log(f"Erro ao fazer commit: {str(e)}")

    def push_changes(self):
        if not self.repo:
            messagebox.showwarning("Aviso", "Abra um repositório primeiro.")
            return

        try:
            self.log("Enviando alterações para o GitHub (git push)...")
            origin = self.repo.remote(name="origin")
            origin.push()
            self.log("Push concluído com sucesso!")
        except GitCommandError as e:
            self.log(f"Erro ao fazer push (Verifique suas credenciais/Token):\n{str(e)}")
        except Exception as e:
            self.log(f"Erro inesperado no push: {str(e)}")

    def browse_clone_destination(self):
        folder = filedialog.askdirectory(title="Selecione onde clonar o projeto")
        if folder:
            self.entry_clone_dest.delete(0, "end")
            self.entry_clone_dest.insert(0, folder)

    def execute_clone(self):
        url = self.entry_clone_url.get().strip()
        dest = self.entry_clone_dest.get().strip()

        if not url or not dest:
            messagebox.showwarning("Aviso", "Preencha a URL do repositório e a pasta de destino.")
            return

        try:
            self.log(f"Iniciando clone de {url} para {dest}...")
            Repo.clone_from(url, dest)
            messagebox.showinfo("Sucesso", "Repositório clonado com sucesso!")
            self.log("Clone concluído com sucesso!")

            if messagebox.askyesno("Abrir Repositório", "Deseja abrir o repositório clonado no Workspace agora?"):
                self.repo = Repo(dest)
                self.repo_path = dest
                self.lbl_path.configure(text=f"Pasta: {os.path.basename(dest)}")
                self.tabview.set("Workspace & Commit")
                self.refresh_status()
                self.load_commit_history()

        except Exception as e:
            messagebox.showerror("Erro no Clone", f"Não foi possível clonar:\n{str(e)}")
            self.log(f"Erro no clone: {str(e)}")

    def save_git_identity(self):
        username = self.entry_username.get().strip()
        email = self.entry_email.get().strip()

        if not username or not email:
            messagebox.showwarning("Aviso", "Preencha o nome e o e-mail.")
            return

        try:
            if self.repo:
                with self.repo.config_writer() as writer:
                    writer.set_value("user", "name", username)
                    writer.set_value("user", "email", email)
                self.log(f"Configuração local atualizada: {username} <{email}>")
                messagebox.showinfo("Sucesso", "Usuário e E-mail configurados para este repositório!")
            else:
                g = Git()
                g.config("--global", "user.name", username)
                g.config("--global", "user.email", email)
                self.log(f"Configuração global atualizada: {username} <{email}>")
                messagebox.showinfo("Sucesso", "Usuário e E-mail configurados globalmente no Git!")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao salvar configuração: {str(e)}")

    def apply_github_token(self):
        if not self.repo:
            messagebox.showwarning("Aviso", "Abra um repositório na aba 'Workspace & Commit' primeiro.")
            return

        token = self.entry_token.get().strip()
        if not token:
            messagebox.showwarning("Aviso", "Insira o Personal Access Token.")
            return

        try:
            origin = self.repo.remote(name="origin")
            url = list(origin.urls)[0]

            if "https://" in url:
                clean_url = url.replace("https://", "")
                if "@" in clean_url:
                    clean_url = clean_url.split("@")[1]

                authenticated_url = f"https://{token}@github.com/{clean_url.split('github.com/')[-1]}"
                origin.set_url(authenticated_url)
                self.log("Token aplicado com sucesso na URL remota 'origin'!")
                messagebox.showinfo("Sucesso", "Autenticação via Token aplicada no repositório atual!")
            else:
                messagebox.showwarning("Aviso", "A URL do remote deve ser HTTPS para aplicar o token.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao aplicar token: {str(e)}")


if __name__ == "__main__":
    app = GitVisualApp()
    app.mainloop()