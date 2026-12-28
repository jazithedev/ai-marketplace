<?php

declare(strict_types=1);

namespace App\Module\Shipping\Application;

interface CarrierGateway
{
    public function book(string $address, int $weightInGrams): void;
}
