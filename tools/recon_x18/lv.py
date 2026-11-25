import struct,sys,math
def load(path):
    b=open(path,'rb').read()
    ver,cnt,size,sy=struct.unpack_from('<IIff',b,0)
    box=struct.unpack_from('<6f',b,16)
    off=56
    rowlen=int(math.floor((box[5]-box[2])/size+1e-3+1.5))
    def pos(i):
        p=off+21*i+16
        xz=int.from_bytes(b[p:p+3],'little'); y=struct.unpack_from('<H',b,p+3)[0]
        x=(xz//rowlen)*size+box[0]; z=(xz%rowlen)*size+box[2]
        return (round(x,3), round(y/65535*sy+box[1],3), round(z,3))
    return ver,cnt,pos
if __name__=='__main__':
    ver,cnt,pos=load(sys.argv[1])
    print('ver',ver,'count',cnt)
    for a in sys.argv[2:]:
        print(a, pos(int(a)))
