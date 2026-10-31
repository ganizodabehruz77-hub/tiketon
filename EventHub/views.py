from django.shortcuts import render, redirect,get_object_or_404
from django.http import HttpResponse
from django.contrib.auth import authenticate, login, logout,update_session_auth_hash
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.urls import reverse
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from EventHub.models import Profile
from .models import *
from django.contrib import messages
from django.db.models import Sum,Q,Count


@login_required(login_url='login')
def create_event(request):
    if not request.user.is_staff:
        return HttpResponse('permission denied',status=403)
    if request.method=='POST':
        if float(request.POST['price'])<0 or int(request.POST['total_seats']) < 1:
            return render(request,'create_event.html',{'error':'price should be  higher than 0 and toatl seats higher than 1','categories':Category.objects.all(),'venues':Venue.objects.all()})
        Event.objects.create(
            title = request.POST['title'],
            description = request.POST['description'],
            category_id = request.POST['category'],
            venue_id = request.POST['venue'],
            date = request.POST['date'],
            price = request.POST['price'],
            total_seats = request.POST['total_seats'],
            available_seats = request.POST['total_seats'],
            image = request.FILES.get('image'),
            is_active = request.POST.get('is_active') == 'on'
        )
        return redirect('event_list')
    return render(request,'create_event.html',{'categories':Category.objects.all(),'venues':Venue.objects.all()})



@login_required(login_url='login')
def update_event(request,pk):
    if not request.user.is_staff:
        return HttpResponse('permission denied',status=403)
    item = get_object_or_404(Event,pk=pk)
    if request.method=='POST':
        data = request.POST
        image = request.FILES.get('image')
        item.title = data['title']
        item.description = data['description']
        item.category_id = data['category']
        item.venue_id = data['venue']
        item.date = data['date']
        item.price = data['price']
        item.is_active = data.get('is_active') == 'on'
        if image:
            item.image = image
        item.save()   
        return redirect('event_detail',pk=pk )
    return render(request,'update_event.html',{'item':item,'categories':Category.objects.all(),'venues':Venue.objects.all()})



@login_required(login_url='login')
def delete_event(request,pk):
    if not request.user.is_staff:
        return HttpResponse('permission denied',status=403)
    item = get_object_or_404(Event,pk=pk)
    if request.method=='POST':
        item.delete()
        return redirect('event_list')
    return render(request,'delete_event.html',{'item':item})


def event_list(request): 
    q = request.GET.get('q','')
    category = request.GET.get('category','')
    date_from = request.GET.get('date_from','')
    date_to = request.GET.get('date_to','')
    price_min = request.GET.get('price_min','')
    price_max = request.GET.get('price_max','')
    sort = request.GET.get('sort','')    
    events = Event.objects.filter(is_active=True).select_related('category', 'venue').order_by('date')
    if q:
        events = events.filter(title__icontains=q)
    if category.isdigit():
        events = events.filter(category_id = category)
    if date_from:
        events = events.filter(date__gte=date_from)
    if date_to:
        events = events.filter(date__lte=date_to)
    try:
        if price_min:
            events = events.filter(price__gte=price_min)
        if price_max:
            events = events.filter(price__lte=price_max)
    except Exception as e :
        print(e)
    if sort == 'price':
        events = events.order_by('price')
    elif sort == '-price':
        events = events.order_by('-price')
    else:
        events = events.order_by('date')
        
    return render(request, 'event_list.html', {'events': events,"categories":Category.objects.all()})

def event_detail(request, pk):
    event = get_object_or_404(Event, pk=pk)
    similar = Event.objects.filter(category=event.category, is_active=True).exclude(pk=event.pk)[:4]
    return render(request, 'event_detail.html', {'event': event,"similar":similar})



def register(request):
    if request.method=='POST':
        data = request.POST
        username = data['username']
        email = data['email']
        p1 = data['password1']
        p2 = data['password2']
        if not username or not email or not p1 or not p2:
            return render(request,'register.html',{'error':'all inputs are requared'})
        if p1!=p2:
            return render(request,'register.html',{'error':'password do not match'})
        if User.objects.filter(username=username).exists():
            return render(request,'register.html',{'error':"username already exists"})
        if User.objects.filter(email=email).exists():
            return render(request,'register.html',{'error':"Email already exists"})
        
        user = User.objects.create_user(
            username = username,
            email = email,
            password=p1,
            is_active = False
        )
        Profile.objects.create(user=user)
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        url = request.build_absolute_uri(
            reverse('activate',kwargs={'uid64':uid,'token':token})
        )
        try:
            send_mail(
                subject='Email confirmation',
                message=f'hello {user.username}\n activate your acount{url}',
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[email],
                fail_silently=False
            )
        except Exception as e:
            user.delete()
            return render(request,'register.html',{'error':'we could now send the email'})
        return render(request,'email_sent.html')
    return render(request,'register.html')


def activate(request,uid64,token):
    try:
        uid = force_bytes(urlsafe_base64_decode(uid64))
        user = User.objects.get(pk=uid)
    except Exception as e:
        print(e)
        user = None
    if user and default_token_generator.check_token(user,token):
        user.is_active = True
        user.save()
        return redirect('login')
    return HttpResponse('<h1>token is not valid</h1>')


def login_user(request):
    if request.method == 'POST':
        data = request.POST
        user = authenticate(request, username=data.get('username', ''),
                            password=data.get('password', ''))
        if user:
            login(request, user)
            return redirect('event_list')
        return render(request, 'login.html', {'error': 'Wrong username or password'})
    return render(request, 'login.html')


@login_required(login_url='login')
def logout_user(request):
    logout(request)
    return redirect('login')


@login_required(login_url='login')
def profile(request):
    p = Profile.objects.get(user=request.user)
    if request.method=='POST':
        p.phone = request.POST['phone']
        avatar = request.FILES.get('avatar')
        if avatar:
            p.avatar = avatar
        p.save()
        return redirect('profile')
    return render(request,'profile.html',{'profile':p})




def password_reset(request):
    if request.method=='POST':
        email = request.POST.get('email','')
        user = User.objects.filter(email__iexact=email).first()
        if user:
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            url = request.build_absolute_uri(
                reverse('password_reset_confirm',kwargs={'uidb64':uid,"token":token})
            )
            send_mail(
                subject='Password reset',
                message=f"Hello {user.username} \n reset your password {url}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email]
            )
            
        return render(request,'password_reset_done.html')
    return render(request,'password_reset.html')

def password_reset_confirm(request,uidb64,token):
    try:
        uid = force_bytes(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except Exception as e:
        user = None
    if not user or not default_token_generator.check_token(user,token):
        return HttpResponse('<h1>token is not valid</h1>')
    
    if request.method =='POST':
        p1 = request.POST['p1']
        p2 = request.POST['p2']
        
        if len(p1)<8:
            return render(request,'password_reset_confirm.html',{'error':"parol min 8 simvol"})
        if p1 != p2:
            return render(request,'password_reset_confirm.html',{'error':'passwords doesnot match'})
        user.set_password(p1)
        user.save()
        return redirect('login')
    return render(request,'password_reset_confirm.html')



        
@login_required(login_url='login')
def change_password(request):
    if request.method=='POST':
        old = request.POST.get('old_password','')
        p1 = request.POST.get('p1','')
        p2 = request.POST.get('p2','')
        if not request.user.check_password(old):
            return render(request,'password_change.html',{'error':"old parol is wrond"})
        if len(p1) < 8:
            return render(request,'password_change.html',{'error':'password is too short it should be more than 7 letter'})
        if p1!=p2:
            return render(request,'password_change.html',{'error':'password doesnot match'})
        request.user.set_password(p1)
        request.user.save()
        
        return redirect('profile')
    return render(request,'password_change.html')
        
    

@login_required(login_url='login')
def book_event(request,pk):
    event = Event.objects.get(pk=pk)
    if request.method=='POST':
        try:
            seats = int(request.POST.get('seats_count',''))
        except Exception as e:
            print(e)
            return redirect('event_detail', pk=pk)
        if not event.is_active:
            messages.error(request, 'this film is not available')
        elif seats < 1 or seats > 10:
            messages.error(request, 'you should take between 1 to 10 ')
        elif seats > event.available_seats:
            messages.error(request, f'seats left {event.available_seats}')
        else:
            Booking.objects.create(
                user = request.user,
                event = event,
                seats_count = seats,
                total_price = seats * event.price
            )
            event.available_seats = event.available_seats - seats
            event.save()
            messages.success(request,'tikets booked')
            return redirect('my_tickets')
    return redirect('event_detail',pk=pk)


@login_required(login_url='login')
def my_tickets(request):
    bookings = Booking.objects.filter(user=request.user).select_related('event', 'event__venue')
    confirmed = bookings.filter(status='confirmed')
    totals = confirmed.aggregate(tickets=Sum('seats_count'), money=Sum('total_price'))
    return render(request, 'my_tickets.html', {'bookings': bookings, 'totals': totals})



@login_required(login_url='login')
def cacnel_booking(request,pk):
    booking = get_object_or_404(Booking, pk=pk,user=request.user)
    if request.method=='POST':
        if booking.status=='cancelled':
            messages.error(request,'it is alreadt cacnelled')
        else:
            booking.status='cancelled'
            booking.save()
            event = booking.event
            event.available_seats +=booking.seats_count
            event.save()
            messages.success(request,'book deleted and seats added back')
    return redirect("my_tickets")
    



def stats(request):
    top_events = Event.objects.annotate(
        tickets=Sum('bookings__seats_count', filter=Q(bookings__status='confirmed'))
    ).order_by('-tickets')[:5]
    categories = Category.objects.annotate(events_count=Count('events'))
    venues = Venue.objects.annotate(events_count=Count('events')).order_by('-events_count')[:5]
    totals = Booking.objects.filter(status='confirmed').aggregate(
        tickets=Sum('seats_count'),
        revenue=Sum('total_price'),
    )
    return render(request, 'stats.html', {
        'top_events': top_events,
        'categories': categories,
        'venues': venues,
        'totals': totals,
    })