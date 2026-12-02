"""A numerical-only MCP tool. No eval, filesystem-read, shell, or network API."""
import ast,json,sys,math,statistics,operator
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
FUNCS={'sum':sum,'mean':statistics.mean,'min':min,'max':max,'abs':abs,'round':round}
def calculate(expression):
 if not isinstance(expression,str) or len(expression)>4000:raise ValueError('expression must be <=4000 characters')
 tree=ast.parse(expression,mode='eval')
 if len(list(ast.walk(tree)))>400:raise ValueError('expression too large')
 def visit(n):
  if isinstance(n,ast.Expression):return visit(n.body)
  if isinstance(n,ast.Constant) and type(n.value) in (int,float):return n.value
  if isinstance(n,(ast.List,ast.Tuple)):return [visit(x) for x in n.elts]
  if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
   v=visit(n.operand);return v if isinstance(n.op,ast.UAdd) else -v
  if isinstance(n,ast.BinOp) and type(n.op) in OPS:return OPS[type(n.op)](visit(n.left),visit(n.right))
  if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in FUNCS and not n.keywords:
   return FUNCS[n.func.id](*[visit(x) for x in n.args])
  raise ValueError('only numbers, lists, + - * /, sum, mean, min, max, abs and round are supported')
 result=visit(tree)
 if not isinstance(result,(int,float)) or not math.isfinite(result) or abs(result)>1e15:raise ValueError('result outside supported numeric range')
 return result

if __name__ == '__main__':
 print(json.dumps({'expression':sys.argv[1], 'result':calculate(sys.argv[1])},allow_nan=False))
