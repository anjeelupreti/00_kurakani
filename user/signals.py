from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from allauth.socialaccount.models import SocialAccount
from allauth.account.signals import user_signed_up
from .models import CustomUser, SocialAccountProfile

@receiver(pre_save, sender=CustomUser)
def handle_user_username(sender, instance, **kwargs):
    """Ensure username is set before saving"""
    if not instance.username and instance.email:
        instance.set_username_from_email()

@receiver(user_signed_up)
def social_user_signed_up(request, user, **kwargs):
    """Handle social signup to update user profile with social data"""
    social_account = SocialAccount.objects.filter(user=user).first()
    
    if social_account:
        extra_data = social_account.extra_data
        print('*'*15)
        print("Social Extra Data:", extra_data)
        
        provider = social_account.provider
        if provider == 'google':
            user.google_id = social_account.uid
        elif provider == 'github':
            user.github_id = social_account.uid
            if 'login' in extra_data:
                user.username = extra_data['login']
        elif provider == 'linkedin_oauth2':
            user.linkedin_id = social_account.uid
        
        if not user.username:
            username = (
                extra_data.get('login') or  
                extra_data.get('username') or  
                extra_data.get('preferred_username') or
                extra_data.get('nickname')
            )
            if username:
                user.username = username.lower() 
        
      
        if 'name' in extra_data:
            names = extra_data['name'].split(' ', 1)
            user.first_name = names[0] if len(names) > 0 else ''
            user.last_name = names[1] if len(names) > 1 else ''
        
        if 'given_name' in extra_data:
            user.first_name = extra_data['given_name']
        if 'family_name' in extra_data:
            user.last_name = extra_data['family_name']
        
        if 'email' in extra_data:
            user.email = extra_data['email']
            user.email_verified = extra_data.get('verified_email', False)
        
        if 'picture' in extra_data:
            user.profile_picture_url = extra_data['picture']
        elif 'avatar_url' in extra_data:  
            user.profile_picture_url = extra_data['avatar_url']
        
        if 'location' in extra_data: 
            user.location = extra_data['location']
        elif 'formatted' in extra_data.get('address', {}): 
            user.location = extra_data['address']['formatted']
        
        if 'bio' in extra_data: 
            user.bio = extra_data['bio']
        
        user.save()
        
        SocialAccountProfile.objects.update_or_create(
            user=user,
            provider=provider,
            defaults={
                'provider_username': extra_data.get('login') or extra_data.get('username', ''),
                'extra_data': extra_data,
                'access_token': social_account.socialtoken_set.first().token if social_account.socialtoken_set.exists() else '',
            }
        )

@receiver(post_save, sender=SocialAccount)
def update_social_profile(sender, instance, created, **kwargs):
    """Update social profile when social account is created/updated"""
    if created or instance.extra_data:
        SocialAccountProfile.objects.update_or_create(
            user=instance.user,
            provider=instance.provider,
            defaults={
                'provider_username': instance.extra_data.get('login') or instance.extra_data.get('username', ''),
                'extra_data': instance.extra_data,
                'access_token': instance.socialtoken_set.first().token if instance.socialtoken_set.exists() else '',
            }
        )