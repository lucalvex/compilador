from visitor import NestiVisitor


OPERADORES_BINARIOS = {
  '+': 'SOMA', '-': 'SUBT', '*': 'MULT', '/': 'DIVI',
  '<': 'CMME', '<=': 'CMEG', '>': 'CMMA', '>=': 'CMAG',
  '==': 'CMIG', '!=': 'CMDG', '&&': 'CONJ', '||': 'DISJ',
}


class GeradorMEPA(NestiVisitor):

  def gerar(self, programa):
    self.linhas = []
    self.nivel = 0
    self.contador_rotulos = 0
    self.visitar(programa)
    return '\n'.join(self.linhas)

  def emitir(self, instrucao):
    self.linhas.append(instrucao)

  def novo_rotulo(self):
    rotulo = f'R{self.contador_rotulos:02d}'
    self.contador_rotulos += 1
    return rotulo

  def marcar(self, rotulo):
    self.emitir(f'{rotulo}: NADA')

  def visitar_lista(self, nos):
    for no in nos:
      self.visitar(no)

  def armazenar(self, simbolo):
    self.emitir(f'ARMZ {simbolo.nivel},{simbolo.deslocamento}')

  # Programa e funções têm a mesma organização interna na AST.
  def visitar_corpo(self, no):
    if no.num_variaveis:
      self.emitir(f'AMEM {no.num_variaveis}')

    self.visitar_lista(no.variaveis)

    if no.funcoes:
      inicio_comandos = self.novo_rotulo()
      self.emitir(f'DSVS {inicio_comandos}')
      self.visitar_lista(no.funcoes)
      self.marcar(inicio_comandos)

    self.visitar_lista(no.comandos)

  def visitar_Programa(self, no):
    self.emitir('INPP')
    self.visitar_corpo(no)
    if no.num_variaveis:
      self.emitir(f'DMEM {no.num_variaveis}')
    self.emitir('PARA')
    self.emitir('FIM')

  def visitar_DeclVariavel(self, no):
    if no.inicializacao is not None:
      self.visitar(no.inicializacao)
      self.armazenar(no.simbolo)

  def visitar_DeclFuncao(self, no):
    funcao = no.simbolo
    nivel_anterior = self.nivel
    self.nivel = funcao.nivel

    # a declaração e as chamadas apontam para o mesmo símbolo.
    # def o rótulo antes do corpo permite a chamada recursiva.
    funcao.rotulo = self.novo_rotulo()
    funcao.rotulo_saida = self.novo_rotulo()

    self.marcar(funcao.rotulo)
    self.emitir(f'ENPR {self.nivel}')
    self.visitar_corpo(no)

    self.marcar(funcao.rotulo_saida)
    if no.num_variaveis:
      self.emitir(f'DMEM {no.num_variaveis}')
    self.emitir(f'RTPR {len(no.parametros)}')

    self.nivel = nivel_anterior

  def visitar_Chamada(self, no):
    if no.tipo != 'void':
      self.emitir('AMEM 1')

    self.visitar_lista(no.argumentos)
    self.emitir(f'CHPR {no.simbolo.rotulo},{no.simbolo.nivel - 1}')

  def visitar_ComandoChamada(self, no):
    self.visitar(no.chamada)
    if no.chamada.tipo != 'void':
      self.emitir('DMEM 1')

  def visitar_Retorno(self, no):
    if no.expressao is not None:
      self.visitar(no.expressao)
      self.armazenar(no.funcao)
    self.emitir(f'DSVS {no.funcao.rotulo_saida}')

  def visitar_Atribuicao(self, no):
    self.visitar(no.expressao)
    self.armazenar(no.simbolo)

  def visitar_Condicional(self, no):
    falso = self.novo_rotulo()
    self.visitar(no.condicao)
    self.emitir(f'DSVF {falso}')
    self.visitar_lista(no.entao)

    if no.senao is None:
      self.marcar(falso)
    else:
      fim = self.novo_rotulo()
      self.emitir(f'DSVS {fim}')
      self.marcar(falso)
      self.visitar_lista(no.senao)
      self.marcar(fim)

  def visitar_Repeticao(self, no):
    inicio = self.novo_rotulo()
    fim = self.novo_rotulo()

    self.marcar(inicio)
    self.visitar(no.condicao)
    self.emitir(f'DSVF {fim}')
    self.visitar_lista(no.corpo)
    self.emitir(f'DSVS {inicio}')
    self.marcar(fim)

  def visitar_Leitura(self, no):
    for simbolo in no.simbolos:
      self.emitir('LEIT')
      self.armazenar(simbolo)

  def visitar_Escrita(self, no):
    for expressao in no.expressoes:
      self.visitar(expressao)
      self.emitir('IMPR')

  def visitar_Literal(self, no):
    self.emitir(f'CRCT {int(no.valor)}')

  def visitar_Variavel(self, no):
    simbolo = no.simbolo
    nivel = self.nivel if simbolo.categoria == 'parametro' else simbolo.nivel
    self.emitir(f'CRVL {nivel},{simbolo.deslocamento}')

  def visitar_OpUnaria(self, no):
    self.visitar(no.operando)
    self.emitir('INVR' if no.op == '-' else 'NEGA')

  def visitar_OpBinaria(self, no):
    self.visitar(no.esquerda)
    self.visitar(no.direita)
    self.emitir(OPERADORES_BINARIOS[no.op])