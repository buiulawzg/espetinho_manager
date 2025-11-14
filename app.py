from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from functools import wraps
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'sua-chave-secreta-aqui')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///espetinho_manager.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ==================== MODELOS ====================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    comandas = db.relationship('Comanda', backref='usuario', lazy=True, cascade='all, delete-orphan')
    despesas = db.relationship('Despesa', backref='usuario', lazy=True, cascade='all, delete-orphan')
    vendas = db.relationship('Venda', backref='usuario', lazy=True, cascade='all, delete-orphan')
    produtos = db.relationship('Produto', backref='usuario', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Comanda(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    cliente_nome = db.Column(db.String(120), nullable=False)
    cliente_telefone = db.Column(db.String(20))
    cliente_endereco = db.Column(db.String(255))
    modo_pagamento = db.Column(db.String(50), default='Dinheiro')  # Dinheiro, Débito, Crédito, PIX
    status_pagamento = db.Column(db.String(20), default='Pendente')  # Pendente, Pago, Cancelado
    valor_total = db.Column(db.Float, default=0.0)
    quantidade_espetinhos = db.Column(db.Integer, default=0)
    observacoes = db.Column(db.Text)
    valor_recebido = db.Column(db.Float)  # Valor recebido em dinheiro
    valor_troco = db.Column(db.Float)  # Valor do troco
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)
    data_pagamento = db.Column(db.DateTime)
    
    itens = db.relationship('ItemComanda', backref='comanda', lazy=True, cascade='all, delete-orphan')

class ItemComanda(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    comanda_id = db.Column(db.Integer, db.ForeignKey('comanda.id'), nullable=False)
    descricao = db.Column(db.String(255), nullable=False)
    quantidade = db.Column(db.Integer, default=1)
    preco_unitario = db.Column(db.Float, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)

class Despesa(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    descricao = db.Column(db.String(255), nullable=False)
    categoria = db.Column(db.String(100))  # Ingredientes, Embalagem, Aluguel, etc
    valor = db.Column(db.Float, nullable=False)
    data_despesa = db.Column(db.DateTime, default=datetime.utcnow)
    pago = db.Column(db.Boolean, default=False)

class Venda(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    comanda_id = db.Column(db.Integer, db.ForeignKey('comanda.id'))
    valor = db.Column(db.Float, nullable=False)
    data_venda = db.Column(db.DateTime, default=datetime.utcnow)

class Produto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    nome = db.Column(db.String(120), nullable=False)
    descricao = db.Column(db.Text)
    custo = db.Column(db.Float, nullable=False)  # Preço de custo
    preco_venda = db.Column(db.Float, nullable=False)  # Preço de venda
    categoria = db.Column(db.String(100))  # Ex: Carne, Frango, Vegetariano
    ativo = db.Column(db.Boolean, default=True)
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)
    
    def lucro_unitario(self):
        return self.preco_venda - self.custo
    
    def margem_lucro(self):
        if self.preco_venda == 0:
            return 0
        return ((self.preco_venda - self.custo) / self.preco_venda) * 100

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ==================== ROTAS DE AUTENTICAÇÃO ====================

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            return render_template('registro.html', erro='Usuário já existe')
        
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        return redirect(url_for('login'))
    
    return render_template('registro.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        
        return render_template('login.html', erro='Usuário ou senha inválidos')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ==================== ROTAS PRINCIPAIS ====================

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Dados para o dashboard
    hoje = datetime.utcnow().date()
    inicio_mes = datetime(hoje.year, hoje.month, 1)
    
    # Vendas do mês
    vendas_mes = db.session.query(db.func.sum(Venda.valor)).filter(
        Venda.user_id == current_user.id,
        Venda.data_venda >= inicio_mes
    ).scalar() or 0.0
    
    # Despesas do mês
    despesas_mes = db.session.query(db.func.sum(Despesa.valor)).filter(
        Despesa.user_id == current_user.id,
        Despesa.data_despesa >= inicio_mes
    ).scalar() or 0.0
    
    # Lucro do mês
    lucro_mes = vendas_mes - despesas_mes
    
    # Vendas do dia
    vendas_dia = db.session.query(db.func.sum(Venda.valor)).filter(
        Venda.user_id == current_user.id,
        db.func.date(Venda.data_venda) == hoje
    ).scalar() or 0.0
    
    # Comandas pendentes
    comandas_pendentes = Comanda.query.filter_by(
        user_id=current_user.id,
        status_pagamento='Pendente'
    ).count()
    
    # Últimas comandas
    ultimas_comandas = Comanda.query.filter_by(
        user_id=current_user.id
    ).order_by(Comanda.data_criacao.desc()).limit(5).all()
    
    return render_template('dashboard.html',
                         vendas_mes=vendas_mes,
                         despesas_mes=despesas_mes,
                         lucro_mes=lucro_mes,
                         vendas_dia=vendas_dia,
                         comandas_pendentes=comandas_pendentes,
                         ultimas_comandas=ultimas_comandas)

@app.route('/comandas')
@login_required
def comandas():
    page = request.args.get('page', 1, type=int)
    comandas = Comanda.query.filter_by(user_id=current_user.id).order_by(
        Comanda.data_criacao.desc()
    ).paginate(page=page, per_page=10)
    
    return render_template('comandas.html', comandas=comandas)

@app.route('/comanda/nova', methods=['GET', 'POST'])
@login_required
def nova_comanda():
    if request.method == 'POST':
        comanda = Comanda(
            user_id=current_user.id,
            cliente_nome=request.form.get('cliente_nome'),
            cliente_telefone=request.form.get('cliente_telefone'),
            cliente_endereco=request.form.get('cliente_endereco'),
            modo_pagamento=request.form.get('modo_pagamento'),
            observacoes=request.form.get('observacoes')
        )
        
        db.session.add(comanda)
        db.session.commit()
        
        return redirect(url_for('editar_comanda', id=comanda.id))
    
    return render_template('nova_comanda.html')

@app.route('/comanda/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar_comanda(id):
    comanda = Comanda.query.get_or_404(id)
    
    if comanda.user_id != current_user.id:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        comanda.cliente_nome = request.form.get('cliente_nome')
        comanda.cliente_telefone = request.form.get('cliente_telefone')
        comanda.cliente_endereco = request.form.get('cliente_endereco')
        comanda.modo_pagamento = request.form.get('modo_pagamento')
        comanda.observacoes = request.form.get('observacoes')
        
        db.session.commit()
        return redirect(url_for('comandas'))
    
    produtos = Produto.query.filter_by(user_id=current_user.id, ativo=True).all()
    return render_template('editar_comanda.html', comanda=comanda, produtos=produtos)

@app.route('/comanda/<int:id>/item', methods=['POST'])
@login_required
def adicionar_item_comanda(id):
    comanda = Comanda.query.get_or_404(id)
    
    if comanda.user_id != current_user.id:
        return jsonify({'erro': 'Não autorizado'}), 403
    
    descricao = request.form.get('descricao')
    quantidade = int(request.form.get('quantidade', 1))
    preco_unitario = float(request.form.get('preco_unitario'))
    
    item = ItemComanda(
        comanda_id=id,
        descricao=descricao,
        quantidade=quantidade,
        preco_unitario=preco_unitario,
        subtotal=quantidade * preco_unitario
    )
    
    db.session.add(item)
    
    # Atualizar total da comanda
    comanda.valor_total += item.subtotal
    comanda.quantidade_espetinhos += quantidade
    
    db.session.commit()
    
    return redirect(url_for('editar_comanda', id=id))

@app.route('/comanda/<int:id>/pagar', methods=['POST'])
@login_required
def pagar_comanda(id):
    comanda = Comanda.query.get_or_404(id)
    
    if comanda.user_id != current_user.id:
        return jsonify({'erro': 'Não autorizado'}), 403
    
    comanda.status_pagamento = 'Pago'
    comanda.data_pagamento = datetime.utcnow()
    
    # Registrar venda
    venda = Venda(
        user_id=current_user.id,
        comanda_id=id,
        valor=comanda.valor_total
    )
    
    db.session.add(venda)
    db.session.commit()
    
    return redirect(url_for('comandas'))

@app.route('/despesas')
@login_required
def despesas():
    page = request.args.get('page', 1, type=int)
    despesas = Despesa.query.filter_by(user_id=current_user.id).order_by(
        Despesa.data_despesa.desc()
    ).paginate(page=page, per_page=10)
    
    return render_template('despesas.html', despesas=despesas)

@app.route('/despesa/nova', methods=['GET', 'POST'])
@login_required
def nova_despesa():
    if request.method == 'POST':
        despesa = Despesa(
            user_id=current_user.id,
            descricao=request.form.get('descricao'),
            categoria=request.form.get('categoria'),
            valor=float(request.form.get('valor')),
            pago=request.form.get('pago') == 'on'
        )
        
        db.session.add(despesa)
        db.session.commit()
        
        return redirect(url_for('despesas'))
    
    return render_template('nova_despesa.html')

@app.route('/despesa/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar_despesa(id):
    despesa = Despesa.query.get_or_404(id)
    
    if despesa.user_id != current_user.id:
        return redirect(url_for('despesas'))
    
    if request.method == 'POST':
        despesa.descricao = request.form.get('descricao')
        despesa.categoria = request.form.get('categoria')
        despesa.valor = float(request.form.get('valor'))
        despesa.pago = request.form.get('pago') == 'on'
        
        db.session.commit()
        return redirect(url_for('despesas'))
    
    return render_template('editar_despesa.html', despesa=despesa)

@app.route('/api/despesa/<int:id>/deletar', methods=['DELETE'])
@login_required
def deletar_despesa(id):
    despesa = Despesa.query.get_or_404(id)
    
    if despesa.user_id != current_user.id:
        return jsonify({'erro': 'Nao autorizado'}), 403
    
    db.session.delete(despesa)
    db.session.commit()
    
    return jsonify({'sucesso': True})

@app.route('/relatorios')
@login_required
def relatorios():
    hoje = datetime.utcnow().date()
    inicio_mes = datetime(hoje.year, hoje.month, 1)
    
    # Dados mensais
    vendas_mes = db.session.query(db.func.sum(Venda.valor)).filter(
        Venda.user_id == current_user.id,
        Venda.data_venda >= inicio_mes
    ).scalar() or 0.0
    
    despesas_mes = db.session.query(db.func.sum(Despesa.valor)).filter(
        Despesa.user_id == current_user.id,
        Despesa.data_despesa >= inicio_mes
    ).scalar() or 0.0
    
    lucro_mes = vendas_mes - despesas_mes
    
    return render_template('relatorios.html',
                         vendas_mes=vendas_mes,
                         despesas_mes=despesas_mes,
                         lucro_mes=lucro_mes)

# ==================== ROTAS DE PRODUTOS ====================

@app.route('/produtos')
@login_required
def produtos():
    page = request.args.get('page', 1, type=int)
    produtos = Produto.query.filter_by(user_id=current_user.id).order_by(
        Produto.data_criacao.desc()
    ).paginate(page=page, per_page=10)
    
    return render_template('produtos.html', produtos=produtos)

@app.route('/produto/novo', methods=['GET', 'POST'])
@login_required
def novo_produto():
    if request.method == 'POST':
        produto = Produto(
            user_id=current_user.id,
            nome=request.form.get('nome'),
            descricao=request.form.get('descricao'),
            custo=float(request.form.get('custo')),
            preco_venda=float(request.form.get('preco_venda')),
            categoria=request.form.get('categoria')
        )
        
        db.session.add(produto)
        db.session.commit()
        
        return redirect(url_for('produtos'))
    
    return render_template('novo_produto.html')

@app.route('/produto/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar_produto(id):
    produto = Produto.query.get_or_404(id)
    
    if produto.user_id != current_user.id:
        return redirect(url_for('produtos'))
    
    if request.method == 'POST':
        produto.nome = request.form.get('nome')
        produto.descricao = request.form.get('descricao')
        produto.custo = float(request.form.get('custo'))
        produto.preco_venda = float(request.form.get('preco_venda'))
        produto.categoria = request.form.get('categoria')
        produto.ativo = request.form.get('ativo') == 'on'
        
        db.session.commit()
        return redirect(url_for('produtos'))
    
    return render_template('editar_produto.html', produto=produto)

@app.route('/api/produto/<int:id>/deletar', methods=['DELETE'])
@login_required
def deletar_produto(id):
    produto = Produto.query.get_or_404(id)
    
    if produto.user_id != current_user.id:
        return jsonify({'erro': 'Nao autorizado'}), 403
    
    db.session.delete(produto)
    db.session.commit()
    
    return jsonify({'sucesso': True})

# ==================== ROTAS API ====================

@app.route('/api/comanda/<int:id>/item/<int:item_id>', methods=['DELETE'])
@login_required
def deletar_item_comanda(id, item_id):
    comanda = Comanda.query.get_or_404(id)
    item = ItemComanda.query.get_or_404(item_id)
    
    if comanda.user_id != current_user.id or item.comanda_id != id:
        return jsonify({'erro': 'Não autorizado'}), 403
    
    comanda.valor_total -= item.subtotal
    comanda.quantidade_espetinhos -= item.quantidade
    
    db.session.delete(item)
    db.session.commit()
    
    return jsonify({'sucesso': True})

@app.route('/api/comanda/<int:id>/deletar', methods=['DELETE'])
@login_required
def deletar_comanda(id):
    comanda = Comanda.query.get_or_404(id)
    
    if comanda.user_id != current_user.id:
        return jsonify({'erro': 'Não autorizado'}), 403
    
    db.session.delete(comanda)
    db.session.commit()
    
    return jsonify({'sucesso': True})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)


