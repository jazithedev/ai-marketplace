<?php

declare(strict_types=1);

namespace App\Module\Shared\Application;

interface EventBus
{
    public function publish(object $event): void;
}
