# 🗄️ Terraform S3 Backend Setup

## O que é o S3 Backend?

O S3 backend armazena o **estado do Terraform** (terraform.tfstate) na AWS, oferecendo:

- ✅ **Compartilhamento** - Equipe usa o mesmo estado
- ✅ **Versionamento** - Histórico de mudanças automático
- ✅ **State Locking** - Previne conflitos com DynamoDB
- ✅ **Segurança** - Estado criptografado no S3
- ✅ **Backup** - S3 versiona automaticamente

**Nota**: Isso NÃO afeta o desempenho da API. É apenas para gerenciar a infraestrutura Terraform.

---

## 📦 Setup Rápido

### Opção 1: Script Automático (Recomendado)

```bash
# 1. Executar script de setup
cd terraform
./setup-backend.sh

# 2. Inicializar Terraform com backend remoto
terraform init -backend-config=backend-config.hcl

# 3. Deploy normal
terraform plan
terraform apply
```

### Opção 2: Setup Manual

```bash
# 1. Criar bucket S3
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET_NAME="airquality-api-terraform-state-${AWS_ACCOUNT_ID}"

aws s3api create-bucket \
  --bucket "${BUCKET_NAME}" \
  --region us-west-2 \
  --create-bucket-configuration LocationConstraint=us-west-2

# 2. Habilitar versionamento
aws s3api put-bucket-versioning \
  --bucket "${BUCKET_NAME}" \
  --versioning-configuration Status=Enabled

# 3. Habilitar criptografia
aws s3api put-bucket-encryption \
  --bucket "${BUCKET_NAME}" \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      }
    }]
  }'

# 4. Criar tabela DynamoDB para locking
aws dynamodb create-table \
  --table-name airquality-api-terraform-locks \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region us-west-2

# 5. Criar backend-config.hcl
cat > backend-config.hcl <<EOF
bucket         = "${BUCKET_NAME}"
key            = "airquality-api/terraform.tfstate"
region         = "us-west-2"
encrypt        = true
dynamodb_table = "airquality-api-terraform-locks"
EOF

# 6. Descomentar backend em main.tf
# Editar main.tf e descomentar o bloco backend "s3"

# 7. Inicializar com backend
terraform init -backend-config=backend-config.hcl
```

---

## 🔄 Migrar Estado Local para S3

Se você já tem um estado local:

```bash
# 1. Executar setup
./setup-backend.sh

# 2. Descomentar backend em main.tf
# Editar main.tf:
# backend "s3" {
#   # Configuration will be loaded from backend-config.hcl
# }

# 3. Reinicializar (vai pedir para migrar)
terraform init -backend-config=backend-config.hcl

# Responda "yes" quando perguntar sobre migração
```

---

## 📁 Estrutura Criada

### S3 Bucket
- **Nome**: `airquality-api-terraform-state-<AWS_ACCOUNT_ID>`
- **Versionamento**: Habilitado
- **Criptografia**: AES256
- **Public Access**: Bloqueado
- **Região**: us-west-2

### DynamoDB Table
- **Nome**: `airquality-api-terraform-locks`
- **Chave**: LockID (String)
- **Billing**: Pay-per-request
- **Região**: us-west-2

### Arquivo Criado
- `backend-config.hcl` - Configuração do backend

---

## 💰 Custos

### S3
- **Armazenamento**: ~$0.023/GB/mês
- **Estado Terraform**: ~1-5MB = **$0.0001/mês**
- **Versionamento**: Adiciona ~$0.0002/mês

### DynamoDB
- **Locking**: Pay-per-request
- **Uso típico**: < 100 requests/mês = **$0.00**

**Total estimado: < $0.01/mês** (praticamente gratuito!)

---

## 🔒 Segurança

O backend S3 é seguro porque:

1. ✅ **Criptografia em repouso** (AES256)
2. ✅ **Acesso privado** (sem public access)
3. ✅ **Versionamento** (recuperação de versões antigas)
4. ✅ **State locking** (previne corrupção)
5. ✅ **IAM policies** (acesso controlado)

---

## 🛠️ Comandos Úteis

```bash
# Ver estado atual
terraform show

# Listar versões do estado no S3
aws s3api list-object-versions \
  --bucket airquality-api-terraform-state-$(aws sts get-caller-identity --query Account --output text) \
  --prefix airquality-api/terraform.tfstate

# Baixar estado manualmente
aws s3 cp s3://airquality-api-terraform-state-$(aws sts get-caller-identity --query Account --output text)/airquality-api/terraform.tfstate ./

# Verificar lock na DynamoDB
aws dynamodb scan --table-name airquality-api-terraform-locks
```

---

## ❓ FAQ

**Q: Preciso do S3 backend?**
A: Não é obrigatório, mas é **altamente recomendado** para produção e trabalho em equipe.

**Q: Posso usar estado local?**
A: Sim! Se você trabalha sozinho, o estado local funciona. O S3 backend é melhor para equipes.

**Q: O que acontece se eu perder o estado?**
A: Com S3 + versionamento, você pode recuperar versões antigas. Com estado local, seria perdido.

**Q: Quanto custa?**
A: Praticamente gratuito: < $0.01/mês para uso normal.

**Q: Como remover o backend S3?**
A:
```bash
# 1. Migrar de volta para local
terraform init -migrate-state

# 2. Deletar recursos
aws s3 rb s3://airquality-api-terraform-state-$(aws sts get-caller-identity --query Account --output text) --force
aws dynamodb delete-table --table-name airquality-api-terraform-locks
```

---

## ✅ Checklist

- [ ] Execute `./setup-backend.sh`
- [ ] Verifique que bucket S3 foi criado
- [ ] Verifique que tabela DynamoDB foi criada
- [ ] Arquivo `backend-config.hcl` foi gerado
- [ ] Descomente backend em `main.tf` (se quiser usar)
- [ ] Execute `terraform init -backend-config=backend-config.hcl`
- [ ] Confirme migração do estado (se tinha local)
- [ ] Execute `terraform plan` normalmente

---

**Pronto!** Seu estado Terraform está seguro e compartilhável no S3! 🎉
