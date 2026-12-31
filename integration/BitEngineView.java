import java.util.Arrays;

/**
 * Java BitEngine boundary: a counted six-bit view of an already RC2-validated
 * primary stream. Retain the original VARNA frame separately. Not a validator
 * for a whole container and not a replacement for the existing BitEngine.
 */
public final class BitEngineView {
    private final byte[] packed;
    private final int count;
    public BitEngineView(byte[] packed, int count) {
        if (count < 0 || (6L*count+7)/8 != packed.length)
            throw new IllegalArgumentException("count/length");
        int pad=(int)((8-6L*count%8)%8);
        if (pad!=0 && (packed[packed.length-1] & ((1<<pad)-1))!=0)
            throw new IllegalArgumentException("padding");
        this.packed=packed.clone(); this.count=count;
        for(int i=0;i<count;i++) {
            int id=get(i);
            if(id==53 || id>=57) throw new IllegalArgumentException("non-semantic ID");
        }
    }
    public int size(){return count;}
    public int get(int i) {
        if(i<0 || i>=count)throw new IndexOutOfBoundsException(i);
        long bit=6L*i; int b=(int)(bit>>>3), shift=(int)(bit&7);
        int word=(packed[b]&255)<<8;
        if(b+1<packed.length)word|=packed[b+1]&255;
        return (word >>> (10-shift)) & 63;
    }
    public boolean member(int i,long rawMask){return ((rawMask >>> get(i))&1L)!=0;}
    public static void main(String[] args) {
        int checks=0;
        for(int n=0;n<=64;n++){
            int[] ids=new int[n]; byte[] bytes=new byte[(6*n+7)/8];
            for(int i=0;i<n;i++){
                int id=i%56; if(id>=53)id++;
                ids[i]=id;
                for(int k=0;k<6;k++)if((id&(1<<(5-k)))!=0){
                    int b=6*i+k; bytes[b/8]|=(byte)(1<<(7-b%8));
                }
            }
            BitEngineView v=new BitEngineView(bytes,n);
            if(v.size()!=n)throw new AssertionError();
            for(int i=0;i<n;i++){
                if(v.get(i)!=ids[i])throw new AssertionError();
                for(int k=0;k<64;k++){
                    if(v.member(i,1L<<k)!=(ids[i]==k))throw new AssertionError();
                    checks++;
                }
            }
        }
        System.out.println(checks+" Java packed-view membership checks passed");
    }
}
