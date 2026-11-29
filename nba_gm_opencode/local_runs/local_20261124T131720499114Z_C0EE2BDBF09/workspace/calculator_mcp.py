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
def handle(msg):
 method=msg.get('method');params=msg.get('params',{})
 if method=='initialize':return {'protocolVersion':'2024-11-05','capabilities':{'tools':{}},'serverInfo':{'name':'nba-gm-calculator','version':'1.0.0'}}
 if method=='ping':return {}
 if method=='tools/list':return {'tools':[{'name':'calculate','description':'Calculate numerical expressions, sums, means and differences using observed player statistics. No outside information is available.','inputSchema':{'type':'object','properties':{'expression':{'type':'string'}},'required':['expression'],'additionalProperties':False}}]}
 if method=='tools/call':
  try:
   if params.get('name')!='calculate':raise ValueError('unknown tool')
   exp=params.get('arguments',{}).get('expression');answer=calculate(exp)
   return {'content':[{'type':'text','text':json.dumps({'expression':exp,'result':answer})}]}
  except Exception as e:return {'isError':True,'content':[{'type':'text','text':str(e)}]}
 raise ValueError('method not supported')
def main():
 for line in sys.stdin:
  try:
   m=json.loads(line)
   if 'id' not in m:continue
   try:response={'jsonrpc':'2.0','id':m['id'],'result':handle(m)}
   except Exception as e:response={'jsonrpc':'2.0','id':m['id'],'error':{'code':-32601,'message':str(e)}}
   print(json.dumps(response),flush=True)
  except Exception:continue
if __name__=='__main__':main()
