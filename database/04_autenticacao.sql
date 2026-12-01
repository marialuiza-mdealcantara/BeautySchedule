-- ============================================================================
-- BeautySchedule — 04_autenticacao.sql (MySQL 8.4)
-- Autenticação, sessão e autorização. Serve para banco novo ou já existente.
-- Execute depois de 02_create_tables.sql (e de 03, se usar os dados de exemplo).
-- Não apaga dados e pode ser executado novamente.
-- ============================================================================

USE beauty_schedule;

SET @falta_perfil = (
    SELECT COUNT(*) = 0 FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'usuarios' AND column_name = 'perfil'
);

SET @ddl = IF(@falta_perfil,
    'ALTER TABLE usuarios ADD COLUMN perfil VARCHAR(20) NOT NULL DEFAULT ''ATENDENTE'',
     ADD CONSTRAINT chk_usuarios_perfil CHECK (perfil IN (''GESTOR'', ''ATENDENTE''))',
    'DO 0');
PREPARE comando FROM @ddl;
EXECUTE comando;
DEALLOCATE PREPARE comando;

-- Gestoras dos dados de demonstração (somente quando a coluna é criada).
UPDATE usuarios SET perfil = 'GESTOR'
WHERE @falta_perfil
  AND email IN ('camila@studiobelle.com.br', 'renata@espacolumiere.com.br');

CREATE TABLE IF NOT EXISTS sessoes (
    token_hash CHAR(64) PRIMARY KEY,
    usuario_id INT NOT NULL,
    salao_id INT NOT NULL,
    csrf_token VARCHAR(64) NOT NULL,
    ultimo_acesso BIGINT NOT NULL,
    expira_em BIGINT NOT NULL,
    CONSTRAINT fk_sessoes_usuario_salao FOREIGN KEY (usuario_id, salao_id)
        REFERENCES usuarios (id, salao_id) ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_sessoes_expira (expira_em)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS tentativas_login (
    chave CHAR(64) PRIMARY KEY,
    total INT NOT NULL,
    inicio BIGINT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
