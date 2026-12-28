from math import radians,isfinite

def dimensions(length,width,t,center,radius,angle,k,kerf):
    if not all(map(isfinite,(length,width,t,center,radius,angle,k,kerf))):
        raise ValueError('Invalid number')
    if min(length,width,t,radius)<=0 or not 0<=kerf<min(t,width) or not 0<=k<=1:
        raise ValueError('Check stock, K and kerf • راجع الأبعاد ومعامل K وعرض القطع')
    if not .1<=abs(angle)<=179:
        raise ValueError('Bend 0.1–179° • زاوية الثني من 0.1 إلى 179 درجة')
    allowance=radians(abs(angle))*(radius+k*t)
    a=center-allowance/2
    b=length-center-allowance/2
    if min(a,b)<.01:
        raise ValueError('Bend exceeds stock • منطقة الثني خارج حدود اللوح')
    return a,b,allowance

def estimate(area_mm2,price,sheet_x,sheet_y,minutes,machine,labor,waste,extra,margin,qty):
    if not all(map(isfinite,(area_mm2,price,sheet_x,sheet_y,minutes,machine,labor,waste,extra,margin,qty))) or min(area_mm2,sheet_x,sheet_y,qty)<=0 or min(price,minutes,machine,labor,waste,extra,margin)<0 or margin>=100 or int(qty)!=qty:
        raise ValueError('Check cost inputs • راجع القيم')
    # Waste is an allowance added to net area. Margin is a share of selling price.
    material=area_mm2/(sheet_x*sheet_y)*price*(1+waste/100)
    run=minutes*(machine+labor)/60
    cost=material+run+extra
    sale=cost/(1-margin/100)
    return material,run,cost,sale,sale*qty
