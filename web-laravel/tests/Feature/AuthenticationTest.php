<?php

namespace Tests\Feature;

use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class AuthenticationTest extends TestCase
{
    use RefreshDatabase;

    public function test_guest_is_sent_to_login_when_opening_dashboard(): void
    {
        $this->get('/')->assertRedirect('/login');
        $this->get('/dashboard')->assertRedirect('/login');
    }

    public function test_user_can_sign_in_and_sign_out(): void
    {
        $user = User::factory()->create(['username' => 'admin', 'password' => 'admin123']);

        $this->post('/login', ['username' => 'admin', 'password' => 'admin123'])
            ->assertRedirect('/dashboard');

        $this->assertAuthenticatedAs($user);
        $this->get('/dashboard')->assertOk();
        $this->post('/logout')->assertRedirect('/login');
        $this->assertGuest();
    }

    public function test_invalid_credentials_keep_user_on_login(): void
    {
        User::factory()->create(['username' => 'admin', 'password' => 'correct-password']);

        $this->from('/login')->post('/login', ['username' => 'admin', 'password' => 'wrong-password'])
            ->assertRedirect('/login')
            ->assertSessionHasErrors('username');

        $this->assertGuest();
    }

    public function test_login_fields_are_required(): void
    {
        $this->post('/login', [])->assertSessionHasErrors(['username', 'password']);
    }
}
